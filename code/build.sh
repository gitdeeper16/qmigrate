set -e
cd /home/claude/qm
for f in p1 p2 p3 p4 p5 p6 p7 p8 p9; do cat md/$f.md; printf '\n\n'; done > paper_body.md
cat paper_body.md md/convert.md > paper.md
pandoc paper_body.md -o paper.tex -s --number-sections --no-highlight --toc-depth=2 \
  -V documentclass=article -V fontsize=11pt -V papersize=a4 -V geometry:margin=26mm -V colorlinks=true \
  -H header.tex -B before.tex --lua-filter=/dev/null 2>/dev/null || pandoc paper_body.md -o paper.tex -s --number-sections --no-highlight -V documentclass=article -V fontsize=11pt -V papersize=a4 -V geometry:margin=26mm -H header.tex -B before.tex
pdflatex -interaction=nonstopmode paper.tex >/tmp/q1.log 2>&1 || true
pdflatex -interaction=nonstopmode paper.tex >/tmp/q2.log 2>&1 || true
grep -E "^!|Overfull|Undefined" /tmp/q2.log | head -15
pdfinfo paper.pdf | grep Pages
