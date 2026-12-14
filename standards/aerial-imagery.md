# Standard: Custom Aerial & Satellite Orthophotos (.cgl)

- **ID:** `aerial-imagery`
- **Status:** `draft` *(Confirm with maintainer before authoring aerial imagery)*
- **Version:** `0.1.0`
- **Applies To:** `aerial`, `orthophoto`, `cgl`

## Questions to Confirm Before Approving
1. **Permitted Imagery Sources & Licensing:** Only open/permissible imagery (e.g., Sentinel/government open ortho/user-provided licensed imagery) to remain compatible with CC-BY-SA 4.0 public distribution.
2. **Zoom Level / Ground Resolution:** ZL19–20 around airports/POIs (required to override MSFS 2024 default terrain) vs ZL17–18 for regional areas?
3. **Color Grading & Cloud Removal:** Color-matching pipeline to blend seamlessly with default MSFS Bing ground textures and remove cloud patches/shadows.
4. **File Size Budget:** Max `.cgl` size per release so GitHub Releases (< 2 GB per asset) remains fast for auto-updater users.
