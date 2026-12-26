#!/usr/bin/env bash
# Build the Docker image, start it, and check the main paths of the web app.
set -euo pipefail
cd "$(dirname "$0")/.."
docker build -q -t apa7-checker . >/dev/null
id=$(docker run -d --rm -e CARD_SECRET=smoke-test -p 18080:10000 apa7-checker); trap 'docker stop "$id" >/dev/null' EXIT
for _ in $(seq 30); do curl -sf localhost:18080/health >/dev/null && break; sleep 0.5; done
expect() { grep -qF "$2" <<<"$3" || { echo "FAILED: $1 (no '$2')"; exit 1; }; }
expect health ok "$(curl -s localhost:18080/health)"
SAMPLE=$(curl -s -F pdf=@out/APA7-Sample-Project-Report.pdf localhost:18080/)
expect "sample passes" "0 fail, 0 warn" "$SAMPLE"
expect "sample scores 100 and is approved" "class=\"score\">100<" "$SAMPLE"
expect "approved stamp" "stamp green" "$SAMPLE"
GUIDE=$(curl -s -F pdf=@out/APA7-Project-Report-Guidelines.pdf localhost:18080/)
expect "guide fails" "Body font is LiberationSans" "$GUIDE"
expect "revise stamp" "stamp red" "$GUIDE"
expect "how to fix" 'class="how"' "$GUIDE"
expect "page preview" 'class="thumb"' "$GUIDE"
expect "false-alarm link" "issues/new?" "$GUIDE"
expect "docx accepted" "Word file:" "$(curl -s -F pdf=@out/APA7-Sample-Project-Report.docx localhost:18080/)"
code=$(grep -o 'Verification code <b>[A-Z2-7-]*' <<<"$SAMPLE" | sed 's/.*<b>//')
expect "verify genuine" "Genuine" "$(curl -s -F pdf=@out/APA7-Sample-Project-Report.pdf -F score=100 -F "code=$code" localhost:18080/verify)"
expect "verify tampered" "No match" "$(curl -s -F pdf=@out/APA7-Sample-Project-Report.pdf -F score=90 -F "code=$code" localhost:18080/verify)"
expect "not a pdf" "is not a PDF or Word" "$(curl -s -F pdf=@README.md localhost:18080/)"
head -c 2000 /dev/urandom | sed '1s/^/%PDF-1.7\n/' > /tmp/apa7-junk.pdf
expect "damaged pdf" "could not be read" "$(curl -s -F pdf=@/tmp/apa7-junk.pdf localhost:18080/)"; rm -f /tmp/apa7-junk.pdf
echo ok
