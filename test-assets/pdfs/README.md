# Test PDFs

Generated test files for AI Money Mentor upload flows.

## Portfolio Scenarios
- `portfolio_cams_transactions_text.pdf`  
  Expected: deterministic portfolio parser should extract schemes + transactions.
- `portfolio_kfintech_summary_text.pdf`  
  Expected: summary fallback parser should extract schemes from AMC/Folio/Scheme/Units/NAV/Value rows.
- `portfolio_scanned_image.pdf`  
  Expected: OCR fallback path.

## Tax Scenarios
- `form16_text_sample.pdf`  
  Expected: deterministic Form16 parser extracts salary and deduction fields.
- `form16_scanned_image.pdf`  
  Expected: OCR + fallback path.

## Negative Scenario
- `invalid_noise_document.pdf`  
  Expected: parser warnings/errors; no meaningful analysis.
