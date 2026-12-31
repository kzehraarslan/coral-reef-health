# Production asset provenance

The background and favicon preserve the approved design. The three selectable coral photographs (150, 642 and 450) were supplied by the project maintainer for demonstration. The previous examples (430, 540 and 410) were identified by the maintainer as originating from the Bleached folder of [BHD Corals — Sonain Jamil](https://www.kaggle.com/datasets/sonainjamil/bhd-corals), and reported that Kaggle links to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). On 2026-12-31 the Kaggle data card for BHD Corals, version 1, was directly inspected and confirmed to list Sonain Jamil as the uploader and CC BY 4.0 as the dataset license. The card asks researchers to cite Jamil, S., Rahman, M. U., & Haider, A. (2021), *Bag of Features (BoF) Based Deep Learning Framework for Bleached Corals Detection*, Big Data and Cognitive Computing, 5(4), 53, [DOI: 10.3390/bdcc5040053](https://doi.org/10.3390/bdcc5040053). The method dialog includes this citation. The source attribution and license are retained in the application based on the project dataset context; the new samples’ specific source folders, ground-truth labels and individual licensing have not been independently verified. The data card does not identify individual original photographers or underlying image sources in its provenance section; retain any additional original credits if supplied. Dataset-level licensing does not independently establish third-party rights. Confirm the new examples' original dataset paths and any applicable original rights before public deployment. The synthetic RGB fixture remains available for regression testing. No prerecorded enhanced output is used; all example and upload actions call the API.

| File | Source | SHA-256 |
| --- | --- | --- |
| public/assets/ocean.webp | design/ocean-signature-v1/assets/ocean.webp | 63ffd63a322febd0d81aceb054d2793b8c660d4110e91be88fa217308fbf849a |
| public/assets/favicon.png | design/ocean-signature-v1/assets/favicon.png | e165fdaaf744b5bb714d4c81969ea0c7afb097e05acac126714f4ceb71052878 |
| public/assets/original.png | tests/fixtures/synthetic_rgb.png | c2366463468b9df46f6bd2bfb7af37688cbeeff6c7702ad8f096c698bd419212 |

The selectable examples are `public/assets/reef-150.png`, `public/assets/reef-642.png`, and `public/assets/reef-450.png` (maintainer-supplied WebP images converted to PNG at their original 227 × 227 resolution; processed outputs are modified by AquaEnhance). The previous PNGs remain available for historical validation reproducibility and are not displayed in the gallery. The license above concerns the example images, not the software as a whole.

The original ocean provenance record is preserved in
`OCEAN_PROVENANCE.md` and the legacy asset directory. The synthetic fixture's source and hash are in the table above.
`design/ocean-signature-v1/assets/ASSET_PROVENANCE.json` is the historical
TASK 11 prototype record; it does not describe the current synthetic example.
The previous coral photograph is retained only in historical local work; it is
not shipped by this delivery tree. See docs/DISTRIBUTION.md for history and rights
limitations. Existing legitimate authorship and disclosures remain preserved.
