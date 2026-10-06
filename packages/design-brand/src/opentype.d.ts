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
