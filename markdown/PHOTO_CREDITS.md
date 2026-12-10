# Photography and library sources

I selected real stock photographs for the public pages and the management login.
The light theme uses a sunny exterior. At the owner's request, the homepage now
uses an AI-expanded framing of that photograph, and the dark theme uses an
AI-edited night version of the owner's Kent Rebman twilight photograph.
These show different properties. I have not presented
them as CK listings or as photographs of Omaha neighborhoods.

| Photograph | Photographer and original | Local files in static/img/estates/ |
| --- | --- | --- |
| Sunny red house | [Zac Gudakov on Unsplash](https://unsplash.com/photos/wwqZ8CM21gg) | day.webp, day-small.webp, neighborhood-day.webp, neighborhood-day-small.webp |
| Sunny red house, AI-expanded banner | Zac Gudakov source above | day-banner-wide.webp, day-banner-wide-small.webp |
| Neighborhood, AI-edited from twilight to night | [Kent Rebman on Unsplash](https://unsplash.com/photos/Hau9TnHS130), file supplied by the owner | night-kent.webp, night-kent-small.webp |
| Illuminated house at night | [Ryan Liu on Unsplash](https://unsplash.com/photos/u3XgNv37qC0) | night.webp, night-small.webp |
| Estate in the evening | [Marco Bianchetti on Unsplash](https://unsplash.com/photos/28RpzhHlLQ0) | neighborhood-night.webp, neighborhood-night-small.webp |

I downloaded the original Zac Gudakov, Ryan Liu and Marco Bianchetti photographs under the [Unsplash License](https://unsplash.com/license),
checked on November 21, 2026. I resized and compressed them to WebP for local
delivery. The browser crops them to fit their containers. Ryan Liu and Marco
Bianchetti's files are retained from the previous version; the current night
slots use the Kent Rebman edit. I preserved the original downloaded file on the
owner's machine. I used the built-in image editing tool for the two new variants,
then exported WebP copies. The public credits identify both AI edits.

The public footer links to `/photo-credits/`. Missing listing photos are labeled
as stock. An existing uploaded property photo takes precedence over that fallback.
US-04 now provides the four-photo upload and replacement workflow.

## Confirmation library

I vendored [SweetAlert2](https://github.com/sweetalert2/sweetalert2) version
11.26.25 from its pinned npm distribution through jsDelivr. The JavaScript and
stylesheet are in `static/vendor/`, with the MIT license in
`static/vendor/sweetalert2.LICENSE`. I applied CK's existing light and dark theme
colors to its dialogs. The site serves this library locally.

## Demonstration photos for the four sample listings

The four sample listings made by `python manage.py seed_demo_listings` each have four photographs: an exterior, two interior views and a floor plan. The exterior and interior photographs are real stock photographs from Unsplash. The floor plans are real drawings from Wikimedia Commons. None of them is AI generated. They are stock images and do not show the sample addresses, which are fictional. The upload form resizes each copy to 1600 pixels on the long side and saves it as a JPEG.

| Sample listing | Slot | Source and credit | Reuse terms |
| --- | --- | --- | --- |
| 7315 Hickory Lane | 1, exterior | [Roger Starnes Sr on Unsplash](https://unsplash.com/photos/a-modern-brick-house-with-a-green-lawn-_jh0Rx42TzQ) | Unsplash License |
| 7315 Hickory Lane | 2, interior | [Clay Banks on Unsplash](https://unsplash.com/photos/elegant-living-room-with-fireplace-wooden-dresser-and-bay-window-DpSTeVlaJw4) | Unsplash License |
| 7315 Hickory Lane | 3, interior | [Clay Banks on Unsplash](https://unsplash.com/photos/modern-kitchen-with-wooden-cabinets-and-island-XU_ODlSO9ac) | Unsplash License |
| 7315 Hickory Lane | 4, floor plan | [Usernet123u, Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Ranch_Style_house_plans_Arlington_Texas.jpg) | CC BY-SA 4.0 |
| 4120 Chandler Place | 1, exterior | [Avi Werde on Unsplash](https://unsplash.com/photos/a-charming-tudor-style-home-with-a-beautiful-yard-VcWqA204WWY) | Unsplash License |
| 4120 Chandler Place | 2, interior | [Tile Merchant Ireland on Unsplash](https://unsplash.com/photos/a-living-room-filled-with-furniture-and-a-fire-place-TPzXRLb64XM) | Unsplash License |
| 4120 Chandler Place | 3, interior | [Alex Tyson on Unsplash](https://unsplash.com/photos/a-living-room-with-hard-wood-floors-and-white-walls-B-HL2Y6HUnc) | Unsplash License |
| 4120 Chandler Place | 4, floor plan | [Samuelchin, Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Simon_house_floor_plan.jpg) | CC BY-SA 3.0 |
| 906 Larimore Court | 1, exterior | [Tanya Barrow on Unsplash](https://unsplash.com/photos/row-of-traditional-brick-houses-along-a-sidewalk-zLHAMgiiois) | Unsplash License |
| 906 Larimore Court | 2, interior | [Jason Briscoe on Unsplash](https://unsplash.com/photos/white-wooden-kitchen-island-and-cupboard-cabinets-near-glass-panel-door-AQl-J19ocWE) | Unsplash License |
| 906 Larimore Court | 3, interior | [Clay Banks on Unsplash](https://unsplash.com/photos/a-living-room-filled-with-furniture-and-a-fire-place-D-IPwXyS9J4) | Unsplash License |
| 906 Larimore Court | 4, floor plan | [William H. Arthur IV, Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Birdcage_first_floor_plan.JPG) | CC0 1.0 |
| 11540 Oakmont Circle | 1, exterior | [Troy Mortier on Unsplash](https://unsplash.com/photos/modern-two-story-house-with-a-dark-garage-door-HckCpdBDeDk) | Unsplash License |
| 11540 Oakmont Circle | 2, interior | [Clay Banks on Unsplash](https://unsplash.com/photos/spacious-living-room-with-stone-fireplace-and-open-kitchen-q6OZdkVVCPA) | Unsplash License |
| 11540 Oakmont Circle | 3, interior | [Clay Banks on Unsplash](https://unsplash.com/photos/a-living-room-filled-with-furniture-and-a-fire-place-aElkU0KsLsU) | Unsplash License |
| 11540 Oakmont Circle | 4, floor plan | [Ernest Geldart, The Metropolitan Museum of Art, via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Bungalow_drawing_--_Floor_Plan_MET_DP804276.jpg) | CC0 1.0 |

Unsplash photographs use the [Unsplash License](https://unsplash.com/license). The floor plans marked CC BY-SA need the author's name, a link to the source and the license kept with any public copy, and any adapted copy must keep the same license. The seed folder holds `manifest.json` (the full list with alt text) and `download.py`, which fetches the files on your own computer.

I verified and downloaded all 16 demo assets on December 9. The JPEGs are included in `seed/demo_photos/` with their manifest so a test deployment can use them without external downloads. The public photo-credits page lists their authors, source links and licenses. The interiors and plans are illustrative and may show different buildings.
