# Fuel maintenance layout review

15 October 2026. For the later vessel-mounted layout see the [storage tanks](tank-air.md) and [fuel connections](fuel-pairs.md). This is an inventory and presentation review of existing geometry. It does not change equipment, routes or connection arrangements, or assess process performance.

Source: `outputs/absorber-review/fast-salt-absorber-review.blend`, the saved complete site derived from the control-annex checkpoint. The inspection scene isolates existing evaluated surfaces and retains their positions and shapes. The source file remains unchanged.

## Existing layout

| Item | Recorded in the saved model |
| --- | --- |
| Maintenance tank exteriors | Six, labeled F1 through F6 in the overview |
| Pressure-server groups | Three, associated in the existing documentation with F1/F2, F3/F4 and F5/F6 |
| Sector service bundles | Six visible bundle envelopes; the D-035/D-038 records describe the individual member tubes |
| Tank gas tubes | Twelve objects, with one supply and one return per tank |
| Floor fuel distribution | Existing paired jackets and a distributor/valve-box envelope |
| Building gas services | Existing supply/off-gas trunks and server branches |

The renders retain the source colors. Silver jackets show existing fuel bundles; blue and purple show the existing supply-gas/off-gas lines. Unrelated equipment, buildings and insulation covers are omitted for visibility. An isolated endpoint at a hidden building is not a newly proposed termination.

## Documented limits

- The installation/interface notes leave tank internals, detailed disconnects and several equipment details unresolved. Closed tank meshes do not show their internal cooling passages.
- The distributor/valve box is an external envelope; the site notes do not specify its internal valve circuit.
- The pressure servers are external equipment envelopes, without an internal control arrangement.
- No dedicated fuel-maintenance P&ID was found under `fastSalt/design/pids/` in this review; that directory currently contains coolant and absorber systems.
- The inspection counts objects and reproduces existing views. It does not establish tube endpoint continuity, complete access, operating sequences or equipment suitability.

## Views and reproduction

- [Overview](../outputs/fuel-maintenance-review/fuel-maintenance-overview.png)
- [One tank pair and its pressure-server gas connections](../outputs/fuel-maintenance-review/fuel-maintenance-pair.png)
- [Rotatable inspection scene](../outputs/fuel-maintenance-review/fuel-maintenance-review.blend)
- [Source hash and object inventory](../outputs/fuel-maintenance-review/review-record.json)

Run `Blender --background --python-exit-code 1 --python scripts/render_fuel_maintenance_review.py` from the repository root. Generated outputs are ignored working files.

References: [sector-to-tank services and later bundle revisions](../../fastSalt/design/interfaces.md#sector-to-maintenance-tank-services--d-035), [existing fuel distribution and pressure-server records](site-study.md#common-heated-fuel-bundles--d-048), and [installation notes](installation.md). These source records include earlier geometry revisions and must be read with their dates.
