"""Make the Kobo's own flavor of an EPUB. It marks every sentence, so the Kobo can use its better reader."""
import re, zipfile
from lxml import etree

X = "{http://www.w3.org/1999/xhtml}"


def mark(data):
    root = etree.fromstring(data)
    body = root.find(X + "body")
    count = [0, 0]

    def spans(text, new_block):
        if new_block or not count[0]:
            count[0] += 1
            count[1] = 0
        out = []
        for part in re.findall(r".+?(?:[.!?]['\"\u201d\u2019]?\s+|$)", text, re.S):
            count[1] += 1
            s = etree.Element(X + "span", {"class": "koboSpan", "id": f"kobo.{count[0]}.{count[1]}"})
            s.text = part
            out.append(s)
        return out

    def walk(el):
        block = el.tag.split("}")[-1] in ("p", "h1", "h2", "h3", "li", "td", "div")
        kids = list(el)
        if el.text and el.text.strip():
            new = spans(el.text, block)
            el.text = None
            for n, s in enumerate(new):
                el.insert(n, s)
        for k in kids:
            if isinstance(k.tag, str):
                if k.tag == X + "img":
                    tail, k.tail = k.tail, None
                    box = spans("x", True)[0]
                    box.text = None
                    el.replace(k, box)
                    box.append(k)
                    k = box
                    k.tail = tail
                else:
                    walk(k)
            if k.tail and k.tail.strip():
                new, at = spans(k.tail, False), el.index(k) + 1
                k.tail = None
                for n, s in enumerate(new):
                    el.insert(at + n, s)
    walk(body)
    outer = etree.Element(X + "div", {"id": "book-columns"})
    inner = etree.SubElement(outer, X + "div", {"id": "book-inner"})
    inner.text, body.text = body.text, None
    for k in list(body):
        inner.append(k)
    body.append(outer)
    return etree.tostring(root, encoding="utf-8", xml_declaration=True, doctype="<!DOCTYPE html>")


def convert(source, target):
    with zipfile.ZipFile(source) as a, zipfile.ZipFile(target, "w") as b:
        for i in a.infolist():
            data = a.read(i)
            if i.filename.endswith(".xhtml") and not i.filename.endswith("nav.xhtml"):
                data = mark(data)
            b.writestr(i, data)
