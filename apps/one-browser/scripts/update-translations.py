#!/usr/bin/env python3
# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           apps/one-browser/scripts/update-translations.py
# Responsibility:   Implements update-translations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Nexus One: generuje pliki .xtb z tłumaczeń utrzymywanych w JSON (NF-8).

Tłumacze edytują `nexus/app/translations/nexus_strings_<język>.json` ({nazwa komunikatu: tekst}).
Plik .xtb
wymaga identyfikatora-odcisku treści angielskiej, który wylicza parser GRIT z drzewa Chromium.
Skrypt
kończy się błędem, gdy tłumaczenie wskazuje nieistniejący komunikat albo komunikat nie ma
tłumaczenia
(pełne pokrycie języków NF-8).

Użycie: update-translations.py <katalog src Chromium>
"""

import html
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRD = os.path.join(REPO, 'nexus', 'app', 'nexus_strings.grd')
TRANSLATIONS = os.path.join(REPO, 'nexus', 'app', 'translations')
PLACEHOLDER_RE = re.compile(r'\$(\w+)')


def messages(src):
    sys.path.insert(0, os.path.join(src, 'tools', 'grit'))
    from grit import grd_reader  # pylint: disable=import-outside-toplevel
    from grit.node import (
        message as grit_message,  # pylint: disable=import-outside-toplevel
    )

    root = grd_reader.Parse(GRD, debug=False, skip_validation_checks=True)
    result = {}
    for node in root.Preorder():
        if isinstance(node, grit_message.MessageNode) and node.IsTranslateable():
            clique = node.GetCliques()[0]
            placeholders = [ph.GetPresentation() for ph in clique.GetMessage().GetPlaceholders()]
            result[node.attrs['name']] = (clique.GetId(), placeholders)
    return result


def render(text, placeholders):
    """Funkcja zwraca tekst tłumaczenia z `$NAZWA` — XML .xtb z elementami <ph name="NAZWA"/>."""
    def replace(match):
        name = match.group(1)
        if name not in placeholders:
            raise SystemExit(f'nieznany symbol zastępczy ${name}')
        return f'<ph name="{name}"/>'
    return PLACEHOLDER_RE.sub(replace, html.escape(text, quote=False))


def main(src):
    known = messages(src)
    for entry in sorted(os.listdir(TRANSLATIONS)):
        match = re.fullmatch(r'nexus_strings_(?P<lang>[\w-]+)\.json', entry)
        if not match:
            continue
        lang = match.group('lang')
        with open(os.path.join(TRANSLATIONS, entry), encoding='utf-8') as translation_file:
            translations = json.load(translation_file)
        unknown = sorted(set(translations) - set(known))
        missing = sorted(set(known) - set(translations))
        if unknown or missing:
            raise SystemExit(f'{entry}: nieznane {unknown}, brakujące {missing}')
        lines = ['<?xml version="1.0" ?>', '<!DOCTYPE translationbundle>', f'<translationbundle lang="{lang}">']
        # Komunikaty o identycznej treści angielskiej mają ten sam identyfikator — jedno
        # tłumaczenie.
        emitted = {}
        for name in sorted(translations, key=lambda key: known[key][0]):
            message_id, placeholders = known[name]
            text = render(translations[name], placeholders)
            if message_id in emitted:
                if emitted[message_id] != text:
                    raise SystemExit(f'{entry}: {name} ma inne tłumaczenie niż komunikat o tej samej treści')
                continue
            emitted[message_id] = text
            lines.append(f'<translation id="{message_id}">{text}</translation>')
        lines.append('</translationbundle>')
        target = os.path.join(TRANSLATIONS, f'nexus_strings_{lang}.xtb')
        with open(target, 'w', encoding='utf-8') as output:
            output.write('\n'.join(lines) + '\n')
        print(f'{target}: {len(translations)} tłumaczeń')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Użycie: update-translations.py <katalog src Chromium>')
    main(sys.argv[1])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
