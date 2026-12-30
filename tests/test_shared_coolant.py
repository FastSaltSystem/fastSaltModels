"""Cross-view checks: shared edits, identity stability and provenance failures."""
from copy import deepcopy
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
ROOT=Path(__file__).resolve().parents[1]
HUB=ROOT.parent/'fastSalt'
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'models')]
from textual_graphics.shared_coolant import coolant
from textual_graphics.assembly_model import document,read
from coolant_assembly import build_model,reactor_interface
import wistr_installation as layout
spec=importlib.util.spec_from_file_location('pid_build_shared_test',HUB/'design/pids/coolant-system/build.py')
pid=importlib.util.module_from_spec(spec);spec.loader.exec_module(pid)

class SharedTests(unittest.TestCase):
    def test_one_source_edit_reaches_both_views(self):
        with tempfile.TemporaryDirectory() as tmp:
            hub=Path(tmp)/'hub';eng=hub/'design/engineering'
            shutil.copytree(HUB/'design/engineering',eng)
            for source in layout.ENGINEERING['sources'].values():
                target=hub/source['path'];target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(HUB/source['path'],target)
            view=hub/'design/pids/coolant-system/coolant-gallery.toml'
            view.parent.mkdir(parents=True);shutil.copyfile(pid.ROOT/'coolant-gallery.toml',view)
            source=eng/'coolant-system.toml';text=source.read_text()
            self.assertIn('value = 0.025',text)
            source.write_text(text.replace('value = 0.025','value = 0.03'))
            model=pid.load(view);pid.validate(model,pid.load(pid.ROOT/'gallery-layout.toml'))
            self.assertEqual(model['lines']['L-101']['od_mm'],1485)
            self.assertEqual(model['lines']['L-201']['wall_mm'],30)
            output=Path(tmp)/'graphics.toml'
            result=subprocess.run([sys.executable,str(ROOT/'scripts/resolve_coolant.py'),'--output',str(output),'--pid-model',str(view)],
                                  env={**os.environ,'FAST_SALT_HUB':str(hub)},capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            graphics=read(output)
            for route in graphics['connections'].values():
                self.assertAlmostEqual(route['spec']['bare_od'],1.485)
                self.assertEqual(route['spec']['wall'],.03)
            self.assertEqual(graphics['metadata']['shared_engineering']['model_sha256'],model['shared_provenance']['model_sha256'])

    def test_adopted_duty_matches_checked_results_and_both_views(self):
        import json
        results=json.loads((HUB/'calculations/reactor/coolant-pressure-results.json').read_text())
        view=pid.load(pid.ROOT/'coolant-gallery.toml')
        doc=document(build_model(layout,reactor_interface(layout,ROOT)))
        for i,letter in enumerate('ABC',1):
            case=results['cases']['Nominal']['circuits'][letter]
            actual=doc['components'][f'leg_{i}.pump']['duty']
            record=view['equipment'][f'P-{100+i}']
            expected=dict(flow_m3_s=results['flow_m3_s'],pressure_rise_pa=case['rise_kPa']*1000,
                          hydraulic_kw=results['flow_m3_s']*case['rise_kPa'],shaft_kw=case['shaft_kW'],
                          electrical_kw=case['electrical_kW'],motor_rating_kw=2000)
            for field,number in expected.items():
                self.assertAlmostEqual(actual[field],number)
                self.assertEqual(actual[field],record[field])
            for field in ('Suction','Discharge'):
                self.assertAlmostEqual(record[field.lower()+'_pressure_bar_g'],case['pressures_bar_g'][field])
        self.assertEqual(view['equipment']['R-101']['core_height_m'],3.4)
        self.assertEqual(view['equipment']['R-101']['mass_flow_kg_s'],18500)
        self.assertEqual(view['lines']['L-101']['temperature_C'],616.85)

    def test_full_loop_loss_change_reaches_both_views(self):
        from types import SimpleNamespace
        changed=deepcopy(layout.ENGINEERING)
        for pair in changed['gallery']['circuits'].values():
            pair['discharge_pressure_bar_g']+=0.1*pair['pump_rise_Pa']/1e5
            pair['pump_rise_Pa']*=1.1
        other=SimpleNamespace(**{k:getattr(layout,k) for k in dir(layout) if k.isupper()})
        other.ENGINEERING=changed
        before=document(build_model(layout,reactor_interface(layout,ROOT)))
        after=document(build_model(other,reactor_interface(other,ROOT)))
        view=coolant.pid_projection(changed)
        for i in (1,2,3):
            a=after['components'][f'leg_{i}.pump']['duty'];b=before['components'][f'leg_{i}.pump']['duty']
            self.assertAlmostEqual(a['electrical_kw'],1.1*b['electrical_kw'])
            self.assertEqual(a['electrical_kw'],view['equipment'][f'P-{100+i}']['electrical_kw'])
        self.assertEqual(before['connections'],after['connections'])
        changed['cases']['normal']['total_mass_flow']['value']=19000
        with self.assertRaisesRegex(ValueError,'three leg flows'):coolant.validate(changed)

    def test_site_placeholders_preserve_gallery(self):
        from wistr_coolant_pid_draft import site_placeholders
        view=pid.load(pid.ROOT/'coolant-gallery.toml')
        original=deepcopy(view)
        base=site_placeholders(view)
        self.assertEqual(original,view)
        self.assertEqual(len(base['lines']),26)
        self.assertEqual(len(base['equipment']),15)
        for i in '123':
            n='10'+i
            self.assertEqual(base['equipment']['SG-'+n]['duty_MWth'],500)
            self.assertEqual(base['lines']['G-'+n]['to'],'H-401.sg'+i)
            self.assertEqual(base['lines']['L-'+n+'R']['to'],'B-501.sg'+n)
        ports={tag+'.'+port for group in ('equipment','boundaries')
               for tag,item in base[group].items() for port in item['ports']}
        for line in base['lines'].values():
            self.assertIn(line['from'],ports)
            self.assertIn(line['to'],ports)
        for group,field,target in [('valves','line','lines'),('relief_devices','line','lines'),
                                   ('instruments','on','lines')]:
            for item in base[group].values():
                self.assertIn(item[field],set(base[target])|set(base['equipment']))
        view['lines']['L-201B']['to']='H-202.B'
        with self.assertRaisesRegex(ValueError,'branch endpoints'):
            site_placeholders(view)

    def test_reordered_tables_keep_physical_assignment(self):
        from types import SimpleNamespace
        changed=deepcopy(layout.ENGINEERING)
        changed['connections']=dict(reversed(list(changed['connections'].items())))
        other=SimpleNamespace(**{k:getattr(layout,k) for k in dir(layout) if k.isupper()})
        other.ENGINEERING=changed
        before=document(build_model(layout,reactor_interface(layout,ROOT)))
        after=document(build_model(other,reactor_interface(other,ROOT)))
        self.assertEqual(before,after)

    def test_shared_override_rejected(self):
        view=tomllib.loads((pid.ROOT/'coolant-gallery.toml').read_text())
        view['lines']['L-101']['wall_mm']=99
        with self.assertRaisesRegex(ValueError,'override'):
            coolant.merge_pid(view,layout.ENGINEERING)

    def test_units_and_missing_ports_rejected(self):
        model=deepcopy(layout.ENGINEERING);model['specifications']['hot']['wall']['unit']='mm'
        with self.assertRaisesRegex(ValueError,'Expected unit m'):coolant.validate(model)
        model=deepcopy(layout.ENGINEERING);model['connections']['L-101']['to']='SG-101.missing'
        with self.assertRaisesRegex(ValueError,'endpoint'):coolant.validate(model)

    def test_unhandled_topology_rejected(self):
        model=deepcopy(layout.ENGINEERING);model['connections']['L-201']['via']=[]
        with self.assertRaisesRegex(ValueError,'unsupported'):coolant.graphics_legs(model)

    def test_changed_worksheet_is_not_silently_adopted(self):
        with tempfile.TemporaryDirectory() as tmp:
            hub=Path(tmp);dest=hub/'design/engineering/coolant-system.toml'
            dest.parent.mkdir(parents=True);shutil.copyfile(coolant.DEFAULT_MODEL,dest)
            for source in layout.ENGINEERING['sources'].values():
                p=hub/source['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(HUB/source['path'],p)
            p=hub/layout.ENGINEERING['sources']['pump']['path'];p.write_text(p.read_text()+'\nChanged worksheet\n')
            with self.assertRaisesRegex(ValueError,'worksheet changed'):coolant.read(dest)

if __name__=='__main__':unittest.main()
