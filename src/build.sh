#!/usr/bin/env bash
# Rebuild both documents: sample report -> PDF -> page images for the guide -> guide -> PDF.
set -euo pipefail
cd "$(dirname "$0")"
OUT=../out; A=../assets
TOPDF="/usr/bin/python3 ../tools/docx_to_pdf.py"
node sample.js "$OUT/APA7-Sample-Project-Report.docx"
zip -qd "$OUT/APA7-Sample-Project-Report.docx" '*/' 2>/dev/null || true
$TOPDF "$OUT/APA7-Sample-Project-Report.docx"
# page images of the sample for the guide: title, abstract, a table page, a figure page
page_with() { for i in $(seq 1 "$(pdfinfo "$OUT/APA7-Sample-Project-Report.pdf" | awk '/^Pages/{print $2}')"); do
  pdftotext -f "$i" -l "$i" "$OUT/APA7-Sample-Project-Report.pdf" - | grep -q "$1" && { echo "$i"; return; }; done; }
shot() { pdftoppm -png -r 110 -f "$1" -l "$1" -singlefile "$OUT/APA7-Sample-Project-Report.pdf" "$A/$2"; }
shot 1 sample-p1; shot 2 sample-p2
shot "$(page_with 'Summary of Test Results')" sample-table
shot "$(page_with 'Entity-Relationship Diagram of the')" sample-figure
node guideline.js "$OUT/APA7-Project-Report-Guidelines.docx"
zip -qd "$OUT/APA7-Project-Report-Guidelines.docx" '*/' 2>/dev/null || true
$TOPDF "$OUT/APA7-Project-Report-Guidelines.docx"
pdfinfo "$OUT/APA7-Sample-Project-Report.pdf" | grep Pages; pdfinfo "$OUT/APA7-Project-Report-Guidelines.pdf" | grep Pages
