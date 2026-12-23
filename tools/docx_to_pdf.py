#!/usr/bin/env python3
"""Convert .docx to .pdf with LibreOffice, updating the table of contents
and page-number fields first (a plain `soffice --convert-to pdf` leaves the
contents page empty).

Usage: docx_to_pdf.py <in.docx> [<out.pdf>]
Run with the system python3 (needs the `uno` module from LibreOffice).
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import uno
from com.sun.star.beans import PropertyValue


def prop(name, value):
    p = PropertyValue()
    p.Name, p.Value = name, value
    return p


def convert(src: Path, dst: Path) -> None:
    profile = tempfile.mkdtemp(prefix="s2n-lo-")
    pipe = f"s2n_{os.getpid()}"
    office = subprocess.Popen([
        shutil.which("soffice") or "soffice", "--headless", "--invisible", "--norestore",
        "--nologo", "--nodefault", f"-env:UserInstallation=file://{profile}",
        f"--accept=pipe,name={pipe};urp;",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver", local)
        ctx = None
        for _ in range(60):
            try:
                ctx = resolver.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
                break
            except Exception:
                time.sleep(0.5)
        if ctx is None:
            raise RuntimeError("could not connect to LibreOffice")
        desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(str(src)), "_blank", 0,
                                           (prop("Hidden", True),))
        # Update twice: the first pass can shift page numbers.
        for _ in range(2):
            idx = doc.getDocumentIndexes()
            for i in range(idx.getCount()):
                idx.getByIndex(i).update()
            doc.getTextFields().refresh()
        # Keep links to interactive/*.html relative, so they work on any computer.
        data = uno.Any("[]com.sun.star.beans.PropertyValue", (prop("ExportLinksRelativeFsys", True),))
        doc.storeToURL(uno.systemPathToFileUrl(str(dst)),
                       (prop("FilterName", "writer_pdf_Export"), prop("FilterData", data)))
        doc.close(True)
        try:
            desktop.terminate()
        except Exception:
            pass
    finally:
        try:
            office.wait(timeout=15)
        except subprocess.TimeoutExpired:
            office.kill()
        shutil.rmtree(profile, ignore_errors=True)


def main():
    if len(sys.argv) not in (2, 3):
        print(__doc__)
        return 2
    src = Path(sys.argv[1]).resolve()
    dst = Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else src.with_suffix(".pdf")
    convert(src, dst)
    print(f"wrote {dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
