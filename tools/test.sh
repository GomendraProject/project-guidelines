#!/usr/bin/env bash
# Self-check: the sample must pass; a copy with planted mistakes must fail on each one.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/apa7check.py out/APA7-Sample-Project-Report.pdf >/dev/null || { echo "sample should pass"; exit 1; }
R=$PWD; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
(cd "$T" && mkdir x && cd x && unzip -q "$R/out/APA7-Sample-Project-Report.docx" \
  && sed -i -e 's/Krasner &amp; Pope, 1988/Krasner \&amp; Pope, 1989/' -e 's/Chapter 4: System Analysis/System Analysis/g' \
            -e 's/>Table 3</>Table 3.1</' -e 's/>Figure 1</>Figure 1:</' -e 's/w:line="480"/w:line="276"/g' -e 's/Patterns of enterprise application architecture/Patterns of Enterprise Application Architecture/' \
            -e 's/Chapter 8: Discussion/Chapter 8: Results and Discussion/g' -e 's/July 10, 2026/July 2026/' \
            -e 's/Bangor, A., Kortum, P. T., &amp; Miller, J. T./Bangor, A., et al./' -e 's|<w:ind w:firstLine="720"/>|<w:ind w:firstLine="0"/><w:jc w:val="both"/>|g' word/document.xml && zip -qr ../b.docx .)
/usr/bin/python3 tools/docx_to_pdf.py "$T/b.docx" "$T/b.pdf" >/dev/null 2>&1
out=$(python3 tools/apa7check.py "$T/b.pdf" || true)
for want in "look like title case" "Chapter 8 is 'Results and Discussion'" "submission date" "not 'et al.'" "first-line indent (only" "Text is justified" "figure labels are not in APA form" "less than double" "follows Chapter 3" "Table 3.1' - number" "(Krasner, 1989)"; do
  grep -qF "$want" <<<"$out" || { echo "missed: $want"; exit 1; }
done
echo "ok"
