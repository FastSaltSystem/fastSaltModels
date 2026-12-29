"""Offline review of the generated Blender sections."""
def review(out,r,shots):
    stepped_dimensions(out,r)
    names={k:sc.name for sc,k in shots}
    captions={
        'port':'Section through the outer steam connection. The dark block marks the end of the tube field. The new opening passes through the 284.6 mm sheet into the half shell. The curved bottom remains continuous.',
        'split':'At the turbine end, blue feedwater splits into two equal branches. The purple steam branches merge toward the outlet. Each elbow meets a separate semicircular manifold through the flat top, 400 mm beyond the tube bank.',
        'access_split':'The four gold covers are pulled 380 mm toward the turbine hall. The gray rings reserve insulation at the two gallery ends. The generator sits above the gray deck.',
        'clearance':'Looking in from the turbine end. The feedwater jacket clears the deck by 1,112.5 mm. The steam jacket clears it by 872.5 mm.',
        'bores':'A horizontal cut through the two Ys shows each bore opening into its two branches. The four curved elbows continue away from the viewer.',
        'risers':'The four 90° connections turn down through the extended sheets. Their centerline bend radius is 460 mm. The inspection covers remain independent.',
        'raised':'Full unit with the sheet face 650 mm above the deck. The two Y connections face the turbine hall. The orange salt inlet is at the other end. The gray block represents the tube bank. Low rails bear on the platform.',
        'stepped':'The orange hot supply and teal cold return have four clear bores, 1,000, 875, 700 and 500 mm. Each diameter serves two curved drops. The gold gas collector sits above the cold salt outlet. The tube bank is hidden.',
        'collector':'The last two 360 mm branches feed the large end of the cold return. The gold collector sits between them. It retains the 600 mm diameter × 1 m envelope. The small top stub is open for future routing.',
        'passage':'Cut through the first pair of drops. The curved passages open into the semicircular salt chambers behind the vertical tube sheets. The four water and steam chambers remain below.',
        'spacing':'Two generators at 5.5 m centers. Gray rings show 400 mm hot and 350 mm cold insulation allowances on the facing large ends. The gap between rings is 500 mm.',
        'complete':'The cold outlet and its collector face the viewer. The long generator uses gray blocks to represent the tube banks. The salt manifolds run just above the four independent bottom chambers.',
        'return':'Viewed from the opposite end. The cold header grows toward the outlet as the eight connections collect flow. Open backs of the half shells face the hidden tube sheets.',
        'open':'Both blue feedwater and both purple steam manifolds are open at the near end. Each has a 305 mm clear diameter and serves seven columns. The gold covers remain at the far end.',
        'closed':'Four removable D-shaped plates sit against the near ends. Bosses and fastener heads illustrate handling and closure locations only.',
        'withdrawn':'The covers are pulled 380 mm along the axes to show removal. Move them clear before bringing in tooling.',
        'below':'The drilled sheets are visible through the full semicircular openings. The two wider steam shells are on the right.',
        'tool':'A compact carriage enters along the open steam channel. The stem shows a retrieval path. The opposite end provides a second approach.',
        'guide':'The shell is hidden to expose the offset arm at the outermost hole. This checks the space occupied by a guide. Plug insertion and handling still require a mockup.',
        'far':'Looking back from the other end reverses the colors. Both ends of every chamber have the same access opening.',
        'service':'All eight covers are present on the 17.958 m full-length envelopes. The walls and sheet extend to the end faces. Allow room beyond them to withdraw the covers and tooling.',
        'shoulder':'The four bottom chambers serve feedwater and steam. The side chambers open into separate salt sheets. This cut removes the ends so the tube seats remain visible.',
        'integral':'Cooled salt leaves the left chamber and hot salt enters on the right. The upper part of each chamber widens toward the bundle as the tubes converge.',
        'long':'One 17.958 m generator with both long plenums. Grey blocks show the tube envelope. Plant tie-ins are still open.',
        'elbows':'The nine salt elbows turn outward in the same plane as the U. The blue water tubes occupy the next plane, 24.6 mm away. The two side half shells show the compact comparison.',
        'assembly':'Eight salt repeats with nine water rows. Water enters on the left and steam exits on the right. This compact salt chamber is too small for one end feed.',
        'ends':'With shells removed, all four bottom sheets and the near salt sheet are visible. The tube ends extend to the chamber face.',
        'bottom':'View from below. Each bottom sheet has seven positions across and 365 rows along its length. This detail shows nine rows.',
        'side':'The vertical salt sheet has nine levels at 42 mm pitch and 364 rows along its length. Eight rows are visible here.',
        'air':'One bank in cross section. Round blue tubes flank the formed orange salt and green air passages. Each intermediate row has four air passages. Alternating the rows shifts their positions.',
        'crown':'Water starts its turn first. The white spaces between tubes in a projection do not establish a clear air path.',
        'row':'One full-height repeat at true proportions. Each leg includes a 7 m contact length.',
        'width':'Round 1 m bore side headers occupy 3.798 m before insulation. This exceeds the gallery pitch by 1.113 m.',
        'trial':'Eight trial takeoffs per side distribute the connections along the chamber. The view uses solid envelope blocks for the tube banks.',
        'headers':'Isolated trial manifolds. Branches overlap the wall envelopes. Internal junctions and plant tie-ins remain open.'
    }
    order=['split','port','access_split','bores','risers','clearance','raised','stepped','collector','passage','complete','spacing','return','open','closed','withdrawn','below','far','tool','guide','service','shoulder','integral','long','elbows','assembly','ends','bottom','side','air','crown','row','width','trial','headers']
    assert set(order)==set(captions)==set(names)
    panels=''.join(f'<figure id="{k}"><a href="{k}.png"><img src="{k}.png" alt="{names[k]}"></a><figcaption><b>{names[k]}</b>{captions[k]}</figcaption></figure>' for k in order)
    (out/'index.html').write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Steam generator • Tube sheets and headers</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#fff;color:#17344b;font:17px/1.5 system-ui,sans-serif}}
main{{max-width:1260px;margin:auto;padding:32px 4%}}h1{{font-size:clamp(28px,4vw,48px);line-height:1.12;letter-spacing:-.035em;margin:10px 0}}
small{{font-weight:700;color:#14726c;letter-spacing:.13em}}nav,aside{{display:flex;flex-wrap:wrap;gap:8px 20px;margin:18px 0}}
nav{{padding:12px 0;border-block:1px solid #c4d6de}}a{{color:#116974;text-underline-offset:4px}}
aside b{{border-left:10px solid;padding-left:7px;font-size:15px}}
section{{display:grid;grid-template-columns:1fr 1fr;gap:26px 22px}}figure{{margin:0;scroll-margin-top:12px}}figcaption{{font-size:15px;margin-top:8px}}figcaption b{{display:block;font-size:18px;margin-bottom:5px}}
img{{display:block;width:100%;height:330px;object-fit:contain;background:#f2f6f9}}figure:first-child{{grid-column:1/-1;display:grid;grid-template-columns:2fr 1fr;gap:25px;align-items:center}}
figure:first-child img{{height:420px}}figure:first-child figcaption{{font-size:19px}}figure:first-child b{{font-size:23px}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}td,th{{text-align:left;padding:9px;border-bottom:1px solid #c8d7dd}}th{{background:#eef4f6}}p{{max-width:82ch}}hr{{border:0;border-top:1px solid #bdccd5;margin:30px 0}}@media(max-width:780px){{section,figure:first-child{{display:block}}figure{{margin-bottom:28px}}img,figure:first-child img{{height:auto;max-height:65vh}}table{{font-size:13px}}}}@media print{{figure{{break-inside:avoid}}nav{{display:none}}}}
</style><main><small>FAST SALT SYSTEM &nbsp; / &nbsp; ENGINEERING STUDY</small>
<h1>Feedwater and steam connections</h1>
<p>The four bottom sheets and their half shells extend {r['secondary_extension_mm']:.0f} mm toward the turbine hall. The two Ys turn down through the flat faces. Sheet tops sit {r['floor_raise_mm']:.0f} mm above the deck, {r['lowered_mm']/1000:.2f} m lower than before. The highest tube reaches {r['height_above_floor_mm']/1000:.2f} m.</p>
<table><tr><th>Clear bore (mm)</th><th>Gallery end</th><th>Y trunk</th><th>Each branch</th></tr>
<tr><td>Feedwater</td><td>375</td><td>275</td><td>195</td></tr>
<tr><td>Steam</td><td>425</td><td>305</td><td>220</td></tr></table>
<p>Only the gallery ends show insulation. These are trial shapes for checking space. Pressure design, full insulation and detailed supports remain open.</p>
<p>Eight 360 mm connections per side link the headers to compact half shells along the 17.958 m generator. Both headers reduce after taps 2, 4 and 6. Click any image for the full view.</p>
<p><strong>Trial spacing of 5.5 m.</strong> Each unit spans 4.25 m at the large ends. See the <a href="../sg-gallery-detail/index.html">six-unit gallery</a> for the revised installation. Scenes 01–22 retain the earlier studies.</p>
<nav><a href="#port">Steam entry section</a><a href="#access_split">Cover travel</a><a href="#bores">Y cutaway</a><a href="#raised">Platform view</a><a href="#passage">Salt section</a><a href="#spacing">Wider pair</a><a href="stepped-pair.svg">New dimensions</a><a href="#withdrawn">End covers</a><a href="#guide">Tool clearance</a><a href="pair.svg">Earlier pair</a><a href="#comparison">Dimensions</a><a href="#ends">Tube sheets</a><a href="#air">Tube profiles</a><a href="#width">Constant headers</a><a href="sg-detail.blend">Blender model</a><a href="layout.csv">All hole centers</a><a href="checks.json">Checks</a></nav>
<aside><b style="border-color:#2165a4">Feedwater</b><b style="border-color:#9c477e">Steam</b><b style="border-color:#cd5128">Hot salt</b><b style="border-color:#178289">Cold salt</b><b style="border-color:#f09733">Salt tubes</b><b style="border-color:#14bba8">Air passages</b></aside>
<section>{panels}</section><a href="stepped-pair.svg"><img style="height:auto" src="stepped-pair.svg" alt="Stepped pair spacing"></a><h2>Earlier gallery pitch with integral chambers</h2><a href="pair.svg"><img style="margin-top:32px;height:auto" src="pair.svg" alt="Earlier pair and insulation clearance"></a><hr><h2 id="comparison">Where the space goes</h2>
<table><tr><th>Salt arrangement</th><th>Bare width</th><th>Longitudinal area per side</th><th>Issue</th></tr>
<tr><td>Stepped round headers</td><td>4.250 m</td><td>0.785 to 0.196 m²</td><td>500 mm jacket gap at 5.5 m centers</td></tr>
<tr><td>Compact half shells</td><td>2.546 m</td><td>0.062 m²</td><td>Only 7.8% of the branch area</td></tr>
<tr><td>Separate round headers</td><td>3.798 m</td><td>0.785 m²</td><td>Too wide before insulation</td></tr>
<tr><td>Tall integral chambers</td><td>2.418 m</td><td>{r['integral_clear_area_m2']:.3f} m²</td><td>{-r['integral_jacket_gap_mm']:.1f} mm jacket overlap</td></tr></table>
<p>In the earlier integral option the two full-length side chambers would hold about {r['gross_two_side_volume_m3']:.1f} m³ per generator before transitions, end closures or internal displacement. Areas are geometric. Flow distribution, pressure loss, flat-wall loading and access remain open. The earlier pair spacing was 2.6851 m with 400 mm hot and 350 mm cold insulation allowances. The earlier elevation drawing retains its original 650 mm lift. Scene 32 returns to that elevation.</p>
<h2>Four bottom sheets and two salt sheets</h2>
<table><tr><th>Per sheet</th><th>Across × along</th><th>Holes</th><th>Span across</th><th>Trial thickness</th></tr>
<tr><td>Feedwater × 2</td><td>7 × 365</td><td>2,555</td><td>393.8 mm</td><td>214.4 mm</td></tr>
<tr><td>Steam × 2</td><td>7 × 365</td><td>2,555</td><td>452.4 mm</td><td>284.6 mm</td></tr>
<tr><td>Hot or cold salt</td><td>9 × 364</td><td>3,276</td><td>426 mm</td><td>30 mm</td></tr></table>
<p>The inside edge of each bottom shell is 14.15 mm from the outer hole in projection. The two centers per bank are 480 mm apart. This leaves 86.2 mm between feedwater plates and 27.6 mm between steam plates. The central column spacing is 228 mm on both banks. The 24.7 mm visual holes on 42 × 49.2 mm centers leave nominal webs of 17.3 and 24.5 mm. Sheet thicknesses, holes and shells are trial geometry only. The tabulated holes represent available positions. Pressure design, thermal expansion, joints, supports and inspection clearances remain open.</p>
<p>Access is geometric only. The model omits closure design, end service aisles, external pipe routing, plug actuation, a robot drive and extraction loads. The full-length layout uses solid plate envelopes. The short sections show the holes.</p>
<a href="#top">Back to top</a></main></html>""",encoding='utf8')

def dimensioned(out,inner,outer,report,level,bottom):
    """Vector end elevations of both units at the existing pitch, dimensions in mm."""
    pitch=report["available_pitch_mm"]
    import math
    from html import escape
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1560" height="1220" viewBox="0 0 1560 1220"><rect width="100%" height="100%" fill="white"/><g font-family="Arial, sans-serif" fill="#203b50">']
    def text(x,y,value,size=18,anchor='start',fill='#203b50',weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}">{escape(value)}</text>')
    def line(x,y,x2,y2,color='#55748a',width=1,dash=''):
        svg.append(f'<path d="M{x},{y} L{x2},{y2}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash or "none"}"/>')
    def poly(xy,c,stroke='none',w=1):
        data=' '.join(f'{x},{y}' for x,y in xy)
        svg.append(f'<polygon points="{data}" fill="{c}" stroke="{stroke}" stroke-width="{w}"/>')
    def dim(x,x2,y,label):
        line(x,y,x2,y)
        for a,s in [(x,1),(x2,-1)]:
            line(a,y-9,a,y+9);poly([(a,y),(a+s*10,y-4),(a+s*10,y+4)],'#55748a')
        text((x+x2)/2,y-9,label,19,'middle','#203b50',600)
    text(60,48,'FAST SALT SYSTEM    /    SG GALLERY     •     GEOMETRY STUDY',16,fill='#167c7d',weight=700)
    text(60,103,'Side manifolds at the current generator spacing',38,weight=700)
    text(60,140,'Section through two adjacent units, looking along the 17.958 m rows. All dimensions in mm.',21)
    sc=.222
    floor=1060
    y=lambda z:floor-(z+level)*sc
    c1=780-pitch*sc/2;c2=780+pitch*sc/2
    line(55,floor,1505,floor,'#354e60',3)
    for idx,center in enumerate([c1,c2]):
        x=lambda a:center+sc*a
        line(center,196,center,floor,'#a5b7c3',1,'9 5')
        for s,color,shade,thick,desc in [(-1,'#117679','#e2f4f3',350,'Cooler salt'),(1,'#c44824','#fbeadf',400,'Hot salt')]:
            path=lambda points:[(x(s*u),y(v)) for u,v in points]
            poly(path([(1209,40),(1209+thick,40),(1209+thick,2925),(1209,2925)]),'#ede8dc','#d0c6b4')
            poly(path(inner),shade)
            poly(path(inner+outer[::-1]),color)
            poly(path([(1030,40),(1060,40),(1060,466),(1030,466)]),'#46627a')
            def toe(slot):
                return bottom[s][slot//7][0]+42*(slot%7-3)
            for a,slot in enumerate([0,2,3,5,6,7,9,10,12]):
                z=85+42*a
                q=(toe(slot)+toe(slot+1))/2
                pos=x(s*q)
                svg.append(f'<path d="M{x(s*1060)} {y(z)} H{x(s*(q+80))} Q{pos} {y(z)} {pos} {y(z+80)} V{y(552)} C{pos} {y(952)} {x(s*(110+24.6*(slot+.5)))} {y(1352)} {x(s*(110+24.6*(slot+.5)))} {y(2940)}" fill="none" stroke="#db8423" stroke-width="1.8"/>')
            for a in range(14):
                u=x(s*toe(a));v=x(s*(110+24.6*a))
                svg.append(f'<path d="M{u} {y(0)} V{y(552)} C{u} {y(952)} {v} {y(1352)} {v} {y(2940)}" stroke="#357db8" stroke-width="2" fill="none"/>')
            for mid,R,b,w in bottom[s]:
                poly(path([(mid-R,0),(mid+R,0),(mid+R,-b),(mid-R,-b)]),'#46627a')
                col='#2165a4' if s<0 else '#9c477e'
                for radius,fill in [(R,col),(R-w,'#f5f8fb')]:
                    poly(path([(mid+radius*math.cos(a*math.pi/60),-b-radius*math.sin(a*math.pi/60)) for a in range(61)]),fill)
            xx=x(s*858)
            svg.append(f'<text x="{xx}" y="{y(2100)}" transform="rotate(-90 {xx} {y(2100)})" text-anchor="middle" fill="{color}" font-weight="bold" font-size="19">{desc}</text>')
        dim(x(-1209),x(1209),y(2925)-15,'2,418 bare')
    dim(c1,c2,174,'2,685.1 center to center')
    left=c2-1559*sc;right=c1+1609*sc
    poly([(left,y(40)),(right,y(40)),(right,y(2925)),(left,y(2925))],'#edada2')
    for x1 in (left,right):line(x1,y(2925),x1,y(40),'#b35719',1.7)
    text((left+right)/2,1003,'482.9 overlap',21,'middle','#a14019',700)
    text(c1,1045,'Feedwater    /    Steam',17,'middle')
    text(c2,1045,'Feedwater    /    Steam',17,'middle')
    text(57,1086,'Annex floor',18)
    text(60,1130,'Sheet elevation 650 above deck. The steam shells clear the deck by 139.2. Red marks jacket overlap.',20,weight=600)
    text(60,1166,'Tan strips show side insulation allowances only. Tube lines are schematic. No allowance for supports, tolerances or thermal movement.',18)
    svg.append('</g></svg>')
    (out/'pair.svg').write_text(''.join(svg),encoding='utf8')

def stepped_dimensions(out,r):
    from math import cos,sin,pi
    gap=r['stepped_jacket_gap_mm']
    spacing=r['stepped_spacing_mm']
    axis=r['stepped_header_axes_mm'][1]
    width=r['stepped_bare_width_mm']
    scale=.132
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1560" height="820" viewBox="0 0 1560 820"><rect width="100%" height="100%" fill="white"/><g font-family="Arial, sans-serif" fill="#173951">']
    def text(x,y,t,size=20,weight=400):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-weight="{weight}" font-size="{size}">{t}</text>')
    def dim(x1,x2,y,t):
        svg.append(f'<path d="M{x1} {y-8}v16m0 -8H{x2}m0 -8v16" stroke="#36526b" fill="none" stroke-width="2"/>')
        text((x1+x2)/2,y-12,t,21,600)
    text(780,64,'Stepped salt headers at the large end',38,700)
    text(780,108,'Looking along the generator axes   •   Dimensions in mm   •   Trial insulation shown in tan',22)
    c1=780-spacing*scale/2
    c2=1560-c1
    dim(c1,c2,179,f'{spacing:,.0f} center to center')
    sh=359
    for x0 in (c1,c2):
        svg.append(f'<path d="M{x0} 180 V687" stroke="#adc1c8" stroke-dasharray="7 6"/>')
        for s,color,thick in ((-1,'#137a81',350),(1,'#c74e2b',400)):
            x=x0+s*axis*scale
            b=sh+(r['stepped_header_elevation_mm']-253)*scale
            svg.append(f'<path d="M{x} {sh} V{b-310*scale} A{310*scale} {310*scale} 0 0 {int(s>0)} {x-s*310*scale} {b} H{x0+s*1060*scale}" stroke="{color}" fill="none" stroke-width="{390*scale}"/>')
            f=x0+s*1060*scale
            svg.append(f'<path d="M{f} {b-213*scale} a{213*scale} {213*scale} 0 0 {int(s>0)} 0 {426*scale} Z" fill="{color}" stroke="#fff" stroke-width="1.5"/>')
            for rad,col in ((525+thick,'#e9e0cc'),(525,color),(500,'white')):
                svg.append(f'<circle cx="{x}" cy="{sh}" r="{rad*scale}" fill="{col}"/>')
            text(x,sh-4,'Hot' if s>0 else 'Cold',21,700)
            text(x,sh+25,'Ø 1,000',18)
        dim(x0-width*scale/2,x0+width*scale/2,693,f'{width:,.0f} bare')
    dim(c1+(axis+925)*scale,c2-(axis+875)*scale,sh,f'{gap:.0f}')
    text(780,760,'Hot allowance 400 mm   •   Cold allowance 350 mm   •   Header axes 1,600 mm from each generator centerline',21)
    svg.append('</g></svg>')
    (out/'stepped-pair.svg').write_text(''.join(svg),encoding='utf8')
