# V-MARS Brand Logo Guidelines

## Official Assets

All official logo assets are located in the `frontend/public/brand/` directory and served statically.

- `public/brand/vmars-logo-header-transparent.png`
  - **Description:** Main app header logo featuring the V-MARS logomark and text wordmark.
  - **Usage:** Main app header, desktop top bar, navigation headers.

- `public/brand/vmars-logo-mark-transparent.png`
  - **Description:** Icon-only mark (logomark) of V-MARS.
  - **Usage:** Sidebar compact layout, mobile headers, loading states, small UI badges, or fallback elements.

- `public/brand/vmars-logo-horizontal-transparent.png`
  - **Description:** Complete logo including logomark, wordmark, and the subtitle/tagline.
  - **Usage:** README, external documentation, landing pages, and splash screens.

- `public/brand/vmars-logo-mark-512.png`
  - **Description:** High-resolution 512x512 PNG app icon.
  - **Usage:** Manifest icon, Apple Touch Icon, mobile PWA configurations.

- `public/brand/favicon.ico`
  - **Description:** Standard 32x32 browser favicon.
  - **Usage:** Browser tab icon in `index.html`.

---

## Brand Compliance & Design Rules

To preserve brand identity, all developments must strictly adhere to the following rules:

1. **Aspect Ratio Preservation:** Never stretch, skew, or distort the logo. Always maintain the original aspect ratio (`h-10 w-auto` or `object-contain`).
2. **Color Integrity:** Do not recolor, apply CSS filters (`invert`, `hue-rotate`), or modify the brand colors of the logo.
3. **No Added Visual Effects:** Do not apply heavy drop-shadows, neon glows, or outer borders to the logo.
4. **Header Cleanliness:** Never use banner-style cards with solid white background borders inside the header app shell. Use the transparent header logo (`vmars-logo-header-transparent.png`).
5. **No Double Wordmarks:** Since the header logo already contains the "V-MARS" text, do not render a duplicate HTML `<span>V-MARS</span>` next to it.
6. **Spacing:** Ensure at least `16px` (or `gap-4`) of breathing space around the logo to maintain high readability.
7. **Responsive Scalability:** On mobile or narrow widths (< 768px), either scale the header logo down or switch to the compact mark variant (`vmars-logo-mark-transparent.png`) to prevent compressing or pushing the search input field.
