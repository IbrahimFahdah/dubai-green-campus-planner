# Dubai Municipality HQ | Architectural references

## Block B photo reconstruction

The two photographs supplied by the user are the facade references. In the first, HQ appears to the left of Block B and the large recess to the right. In the second, the recess appears on the left. The model interprets them as adjacent faces meeting at the fourth-to-fifth and fifth-to-sixth segments of outer way 436235928 (one-based vertex numbering). This orientation is inferred. The core and unphotographed elevations are schematic.

The [profile generator](../planner-api/block_b_model.py) registers each image to its mapped edge and scales it to the common HQ height. In the first image the roof is near pixel row 80 and the grade near 353. The opening extends from roughly row 169 to 273. The second image informs the returns, glass divisions and window recesses. The two upper rows use 24 bays per face. These visual proportions, mullion spacing, colors and recess depths are interpretations, not surveyed dimensions or verified materials. The central roof opening is distinct from the two facade recesses. It remains open through the massing for display.

At the proposed 8 m deck level, the centerline meets a modeled solid spandrel. There is no confirmed access opening, structural connection or matching interior floor. The full mapped outline controls planning checks independently of the visual details.

## Phase 2B · DM Block B

On 13 December 2026 the user identified the building marked with a red X in the supplied overhead screenshot as Dubai Municipality Block B. It is immediately northeast of the main courtyard block, west of the east parking lot, on the HQ side of the intervening street. The roof has a small rectangular central opening. This is a user-provided identification. The screenshot marker is not a footprint or a height measurement. The user supplies the name. The mapped relation has no name or height. The user confirmed equal heights for Block B and HQ. Use the maximum top of the HQ assembly (30.98 m estimated) for both. This does not establish equal floor levels or floor counts.

[OSM relation 15081215](https://www.openstreetmap.org/relation/15081215) v2 in the unchanged Deira extract uses outer way 436235928 and inner way 1126667290. Both are untagged. The earlier way-only reader skipped both. The planner checks for overlapping mapped buildings and imports the relation once. Its net plan area is 1,702.63 m² in EPSG:32640. [Esri World Imagery](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/224095/342698) shows the opening and orientation beside the street. Image date, accuracy, floor levels, wall construction and connection points are unknown. The inner ring is a plan exclusion. Its vertical extent is unknown.

The old Garden Court bridge crosses [19b Street way 139639888](https://www.openstreetmap.org/way/139639888). Its end is 3.71 m from HQ and 20.82 m from Block B. The revised starter crosses [19b Street way 139639889](https://www.openstreetmap.org/way/139639889) once, away from the loop. The alignment uses the middle of the street-facing wall (outer way vertices 4 and 5, counting from one) as a guide. Project the midpoint onto the proposed office wall, bisect that line and project the bisector point back onto both edges. This gives two nearly collinear segments with perpendicular end cuts. Both 4 m ends meet their respective outlines without entering either building. The new 19.32 m alignment ends 44.55 m from HQ. No onward route to HQ is assumed.

The 8 m deck level and 4 m width are retained proposal inputs. The office height and floor count are design inputs too. Neither the drawing nor the crossing establishes structural support, vertical access, road clearance, rights of way or permission. No existing bridge is inferred.

Reviewed 13 December 2026. The [municipal address](https://www.dm.gov.ae/contact/dubai-municipality-head-office/) is Building 20, Baniyas Road, Al Rigga, Deira. The historical project name is City Hall Complex. These references are for the existing HQ only.

## Architecture and dimensions

[The Architecture of the United Arab Emirates, City Hall Complex, printed pp. 54–57](https://modularsa.com/wp-content/uploads/2021/01/The_Architecture_of_the_United_Arab_Emirates.pdf#page=63) documents the 1979 complex by Pacific Consultants International and Civic Design Studio. The entry contains a longitudinal section, north–south section and plans for floors 1, 3 and 7. Its original administrative block has seven storeys. The lower L-shaped office wings, raised corridors completing the perimeter, courtyard space frame and curved chamber need separate representation. A solid extrusion of the outer map outline would obscure those distinctions.

The book reports 18,625 m² of total floor area and 12,500 m² of original site area. Neither figure describes the adjacent parking lot or establishes current as-built quantities.

[OSM way 23978061](https://www.openstreetmap.org/way/23978061) has four sides measuring approximately 56.3, 61.5, 56.3 and 61.5 m in the project snapshot. Computed from consecutive vertices in EPSG:32640 using planner-api/main.py. Treat as horizontal orientation and scale clues only. No verified current roof height, floor elevations, structural grid or bridge connection point was established. Keep regulatory height separate.

## Photographs and roof

- [Municipality 2022 Sustainability Report, PDF page 5](https://dmpmedia.dm.gov.ae/uploads/2024/07/Sustainability-Report-2022.pdf#page=5) shows the front elevation, signage, upper connector, canopy and curved cladding.
- [MIT Libraries, exterior façade, 1978](https://dome.mit.edu/entities/picture/febecc19-ce5d-4585-a363-49f0899a79b7) is an archival reference with rights reserved.
- [AreJay, across the Creek, 15 February 2008](https://commons.wikimedia.org/wiki/File:Dubai_Municipality.jpg) provides a distant view. CC BY 3.0 is available with attribution.
- [Esri World Imagery, roof detail north](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/224095/342697) and [south](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/224096/342697) show the repeating courtyard roof pattern. Acquisition date and accuracy unknown. [Satellite map centered on the HQ](https://www.google.com/maps/@25.26453,55.31173,19z/data=!3m1!1e3) for navigation.

No photos, drawing sheets or imagery were embedded in the application. Confirm reuse rights before including assets. As-built drawings or a measured elevation remain necessary for precise vertical geometry.

## Phase 2 display model

The seventh-floor diagram is registered to the west, north, east and south outline vertices in order. The roof estimate uses the average mapped side length multiplied by the mean grade-to-roof ratios from printed pages 55 and 56 (280/540 and 278/521 on the rendered sheets). This gives roughly 31 m for visual scale only. Floor bands follow the longitudinal section. The gallery, canopy grid, support and partial curved volume are simplified interpretations within the mapped envelope. Colors are illustrative. No verified height is assigned to the HQ. The display geometry never enters planning metrics or bridge checks.
