import { join } from "node:path";
import { distDirectory, finish, readJson, root } from "./shared.mjs";
import { loadPages, visibleText } from "./html.mjs";

const seller = readJson(join(root, "apps/home-site/src/data/seller.json"));
const POSTAL_CODE = /\b\d{2}-\d{3}\b/;
const errors = [];
const pages = loadPages(distDirectory());

for (const page of pages) {
  const footer = page.root.querySelector("footer");
  if (!footer) {
    errors.push(`${page.path}: brak elementu footer`);
    continue;
  }
  const text = visibleText(footer);
  if (text.includes(seller.street) || POSTAL_CODE.test(text)) errors.push(`${page.path}: stopka zawiera adres siedziby`);
  for (const [label, value] of [["KRS", seller.krs], ["NIP", seller.nip], ["REGON", seller.regon]]) {
    if (!text.includes(value)) errors.push(`${page.path}: stopka bez oznaczenia ${label}`);
  }
}
finish("footer-without-address", errors, `${pages.length} stron: stopka bez adresu siedziby, z KRS, NIP i REGON`);
