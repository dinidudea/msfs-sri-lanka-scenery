# Standard: Custom 3D Landmarks, POIs & Buildings

- **ID:** `landmarks-and-pois`
- **Status:** `draft` *(Confirm with maintainer before authoring landmark/building scenery)*
- **Version:** `0.1.0`
- **Applies To:** `landmark`, `building`, `poi`

## Questions to Confirm Before Approving
1. **LOD & Texture Budget:** Target triangle counts per LOD tier and max texture size (e.g., 2048px hero landmarks, 1024px standard buildings)?
2. **Night Lighting:** Emissive window masks, floodlights, aviation obstruction beacons on towers/high-rises?
3. **Regional Architecture:** Rules for Sri Lankan roofs (clay tile), colonial buildings, high-rise towers (Colombo Lotus Tower, World Trade Center), vs cultural structures (which may warrant dedicated standards like `chaityas` or `kovils`)?
4. **POI Markers:** Whether to include MSFS World Map / in-sim POI pins (`LandmarkLocation` XML) for major landmarks.
