#!/usr/bin/env bash
# Self-check: the sample must pass; a copy with planted mistakes must fail on each one.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/apa7check.py out/APA7-Sample-Project-Report.pdf >/dev/null || { echo "sample should pass"; exit 1; }
python3 tools/docxcheck.py out/APA7-Sample-Project-Report.docx >/dev/null || { echo "sample .docx should pass"; exit 1; }
R=$PWD; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
(cd "$T" && mkdir x && cd x && unzip -q "$R/out/APA7-Sample-Project-Report.docx" \
  && sed -i -e 's/Krasner &amp; Pope, 1988/Krasner \&amp; Pope, 1989/' -e 's/Chapter 4: System Analysis/System Analysis/g' \
            -e 's/>Table 3</>Table 3.1</' -e 's/>Figure 1</>Figure 1:</' -e 's/w:line="480"/w:line="276"/g' -e 's/Patterns of enterprise application architecture/Patterns of Enterprise Application Architecture/' \
            -e 's/July 10, 2026/July 2026/' -e 's|10.1080/10447310802205776|10.1080/10447310899999999|' -e 's/argued that the purpose of testing is/argued in order to show that the the purpose of testing is/' -e 's/>Sarita Gurung</>Supervisor: Sarita Gurung</' \
            -e 's|\(<w:sectPr[^>]*>\)|\1<w:pgBorders w:offsetFrom="page"><w:top w:val="single" w:sz="12" w:space="24" w:color="000000"/><w:left w:val="single" w:sz="12" w:space="24" w:color="000000"/><w:bottom w:val="single" w:sz="12" w:space="24" w:color="000000"/><w:right w:val="single" w:sz="12" w:space="24" w:color="000000"/></w:pgBorders>|' \
            -e 's/Bangor, A., Kortum, P. T., &amp; Miller, J. T./Bangor, A., et al./' -e 's|<w:ind w:firstLine="720"/>|<w:ind w:firstLine="0"/><w:jc w:val="both"/>|g' word/document.xml && zip -qr ../b.docx .)
/usr/bin/python3 tools/docx_to_pdf.py "$T/b.docx" "$T/b.pdf" >/dev/null 2>&1
out=$(python3 tools/apa7check.py "$T/b.pdf" || true)
for want in "drawing, logo or border" "supervisor's name alone" "look like title case" "date written in full" "not 'et al.'" "first-line indent (only" "Text is justified" "figure labels are not in APA form" "less than double" "follows Chapter 3" "Table 3.1' - number" "(Krasner, 1989)" "in order to (to)" "Repeated words (typing slips): the the"; do
  grep -qF "$want" <<<"$out" || { echo "missed: $want"; exit 1; }
done
if grep -qF "not checked online" <<<"$out"; then echo "(offline: DOI check skipped)"
else grep -qF "DOI 10.1080/10447310899999999 does not exist" <<<"$out" || { echo "missed: made-up DOI"; exit 1; }; fi
dout=$(python3 tools/docxcheck.py "$T/b.docx" || true)
for want in "Line spacing is not double" "first-line indent" "Text is justified"; do
  grep -qF "$want" <<<"$dout" || { echo "docx check missed: $want"; exit 1; }
done
# a long group author list wraps onto two lines and must still pass
(cd "$T" && rm -rf y && mkdir y && cd y && unzip -q "$R/out/APA7-Sample-Project-Report.docx" \
  && sed -i 's/>Asha Shrestha</>Asha Shrestha Maharjan, Bikash Bahadur Tamang, Chandra Kumar Rai, Dipika Khanal Shrestha, and Elina Gurung Thapa</' word/document.xml && zip -qr ../g.docx .)
/usr/bin/python3 tools/docx_to_pdf.py "$T/g.docx" "$T/g.pdf" >/dev/null 2>&1
python3 tools/apa7check.py "$T/g.pdf" | grep -qF "Title page layout matches" || { echo "wrapped group authors should pass"; exit 1; }
echo "ok"
