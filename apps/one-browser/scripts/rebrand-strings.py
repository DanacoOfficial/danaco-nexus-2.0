#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           apps/one-browser/scripts/rebrand-strings.py
# Responsibility:   Implements rebrand-strings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Nexus One: nazwa produktu w napisach interfejsu Chromium (ADR-0031).

Napisy z nazwą produktu („Chromium”) pochodzą z plików GRIT *_chromium_strings.grd, a ich
tłumaczenia
z plików .xtb. Identyfikator tłumaczenia to odcisk treści komunikatu, więc zmiana tekstu w .grd
odcina
tłumaczenia. Skrypt:
  1. zamienia nazwę produktu w treści komunikatów .grd,
  2. wyznacza (parserem GRIT z drzewa Chromium) stary i nowy identyfikator każdego zmienionego
  komunikatu,
  3. dopisuje do każdego pliku .xtb tłumaczenie pod nowym identyfikatorem, z tą samą zamianą w
  treści.

Skrypt jest wywoływany przez scripts/apply-patches.sh na czystym drzewie (idempotentny względem
tagu).
"""

import os
import pathlib
import re
import sys

PRODUCT = 'Nexus One'
COMPANY = 'Danaco'
GRD_FILES = (
    'chrome/app/chromium_strings.grd',
    'components/components_chromium_strings.grd',
)
# Komunikaty o autorach i prawach autorskich wskazują firmę, nie produkt.
COMPANY_MESSAGES = frozenset({
    'IDS_ABOUT_VERSION_COMPANY_NAME',
    'IDS_ABOUT_VERSION_COPYRIGHT',
    'IDS_ABOUT_TERMS_OF_SERVICE',
})

MESSAGE_RE = re.compile(r'(<message\b[^>]*\bname="(?P<name>[^"]+)"[^>]*>)(?P<body>.*?)(</message>)', re.DOTALL)
TRANSLATION_RE = re.compile(r'<translation id="(?P<id>[^"]+)">(?P<text>.*?)</translation>', re.DOTALL)
XTB_RE = re.compile(r'<file\s+path="(?P<path>[^"]+\.xtb)"')


# „Chromium OS” to nazwa systemu Google (napisy tylko dla ChromeOS) — bez zmian.
PRODUCT_RE = re.compile(r'Chromium(?!\s?OS\b)')


def rebrand(text, name):
    if name in COMPANY_MESSAGES:
        text = text.replace('The Chromium Authors', COMPANY)
        return PRODUCT_RE.sub(COMPANY, text)
    return PRODUCT_RE.sub(PRODUCT, text)


def message_ids(grit_message, grd_reader, path):
    """Funkcja zwraca identyfikatory komunikatów w kolejności dokumentu: [(nazwa, id)]."""
    # Warunki <if> nie wpływają na identyfikatory; zmienne budowy (`_google_chrome`, `_chromium`…)
    # muszą mieć
    # jednak wartość, bo parser wylicza wyrażenia. Wartości są takie jak w budowie Chromium.
    names = set(re.findall(r'\b(_[a-z_]+)\b', ' '.join(re.findall(r'expr="([^"]*)"', pathlib.Path(path).read_text(encoding='utf-8')))))
    defines = {name: False for name in names}
    defines['_chromium'] = True
    root = grd_reader.Parse(path, debug=False, defines=defines, skip_validation_checks=True)
    result = []
    for node in root.Preorder():
        if isinstance(node, grit_message.MessageNode):
            result.append((node.attrs['name'], node.GetCliques()[0].GetId()))
    return result


def main(src):
    sys.path.insert(0, os.path.join(src, 'tools', 'grit'))
    from grit import grd_reader  # pylint: disable=import-outside-toplevel
    from grit.node import (
        message as grit_message,  # pylint: disable=import-outside-toplevel
    )

    for relative in GRD_FILES:
        path = os.path.join(src, relative)
        original = pathlib.Path(path).read_text(encoding='utf-8')
        before = message_ids(grit_message, grd_reader, path)
        names = {}

        def replace(match, names=names):
            body = match.group('body')
            if 'Chromium' not in body:
                return match.group(0)
            names[match.group('name')] = True
            return match.group(1) + rebrand(body, match.group('name')) + match.group(4)

        rebranded = MESSAGE_RE.sub(replace, original)
        pathlib.Path(path).write_text(rebranded, encoding='utf-8')
        after = message_ids(grit_message, grd_reader, path)
        if [name for name, _ in before] != [name for name, _ in after]:
            raise SystemExit(f'{relative}: zmieniła się lista komunikatów')
        # Słownik mapuje stary identyfikator na parę (nazwa komunikatu, nowy identyfikator).
        remap = {old: (name, new) for (name, old), (_, new) in zip(before, after) if old != new}

        translated = 0
        for xtb in XTB_RE.findall(original):
            xtb_path = os.path.normpath(os.path.join(os.path.dirname(path), xtb))
            content = pathlib.Path(xtb_path).read_text(encoding='utf-8')
            additions = []
            for match in TRANSLATION_RE.finditer(content):
                target = remap.get(match.group('id'))
                if target is not None:
                    name, new_id = target
                    additions.append(
                        f'<translation id="{new_id}">{rebrand(match.group("text"), name)}</translation>\n')
            if additions:
                content = content.replace('</translationbundle>', ''.join(additions) + '</translationbundle>')
                pathlib.Path(xtb_path).write_text(content, encoding='utf-8')
                translated += len(additions)
        print(f'{relative}: komunikatów {len(names)}, zmienionych identyfikatorów {len(remap)}, '
              f'tłumaczeń {translated}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Użycie: rebrand-strings.py <katalog src Chromium>')
    main(sys.argv[1])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
