// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-brand/src/opentype.d.ts
// Responsibility:   Implements opentype.d.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
declare module "opentype.js" {
  interface GlyphPath {
    toPathData(decimalPlaces: number): string;
  }
  interface TextOptions {
    letterSpacing?: number;
  }
  interface Font {
    getPath(text: string, x: number, y: number, fontSize: number, options?: TextOptions): GlyphPath;
    getAdvanceWidth(text: string, fontSize: number, options?: TextOptions): number;
  }
  const opentype: { parse(buffer: ArrayBuffer): Font };
  export default opentype;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
