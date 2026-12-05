// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-checks/feeds.mjs
// Responsibility:   Implements feeds.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parse } from "node-html-parser";
import { distDirectory, finish, inputsDirectory, readJson } from "./shared.mjs";

const RFC3339 = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$/;
const IRI = /^(https?:\/\/[^\s]+|urn:[^\s]+)$/;

const text = (node, tag) => node.querySelector(tag)?.text.trim() ?? "";
const children = (node, tag) => node.childNodes.filter((child) => child.rawTagName === tag);

const hasRel = (node, rel) => children(node, "link").some((link) => link.getAttribute("rel") === rel);
const firstText = (node, tag) => children(node, tag)[0]?.text.trim() ?? "";

function identifierErrors(id, label, ids) {
  const errors = [];
  if (!IRI.test(id)) errors.push(`${label}: id nie jest adresem bezwzględnym`);
  if (ids.has(id)) errors.push(`${label}: powtórzony id`);
  ids.add(id);
  return errors;
}

/** Wymagane elementy wpisu Atom (RFC 4287, rozdz. 4.1.2); zwraca błędy i datę updated wpisu. */
function entryErrors(entry, feedAuthor, ids) {
  const errors = [];
  const id = firstText(entry, "id");
  const label = id || children(entry, "title")[0]?.text || "wpis";
  errors.push(...identifierErrors(id, label, ids));
  if (!firstText(entry, "title")) errors.push(`${label}: brak title`);
  const updated = firstText(entry, "updated");
  if (!RFC3339.test(updated)) errors.push(`${label}: updated nie jest datą RFC 3339`);
  if (!hasRel(entry, "alternate")) errors.push(`${label}: brak odsyłacza rel=alternate`);
  if (!feedAuthor && children(entry, "author").length === 0) errors.push(`${label}: brak autora w kanale i we wpisie`);
  return { errors, updated };
}

/** Data updated kanału: poprawna w RFC 3339 i nie wcześniejsza niż najnowszy wpis. */
function feedUpdatedErrors(feed, newest) {
  const feedUpdated = firstText(feed, "updated");
  if (!RFC3339.test(feedUpdated)) return ["updated kanału nie jest datą RFC 3339"];
  return feedUpdated < newest ? ["updated kanału jest wcześniejsze niż najnowszy wpis"] : [];
}

/** Wymagane elementy kanału Atom (RFC 4287, rozdz. 4.1) i wpisów (4.1.2). */
function atomErrors(xml) {
  const errors = [];
  const feed = parse(xml, { lowerCaseTagName: false }).querySelector("feed");
  if (!feed) return ["brak elementu feed"];
  if (!/xmlns="http:\/\/www.w3.org\/2005\/Atom"/.test(xml)) errors.push("brak przestrzeni nazw Atom");
  for (const tag of ["id", "title", "updated"]) if (!text(feed, `> ${tag}`) && !children(feed, tag).length) errors.push(`kanał bez elementu ${tag}`);
  const feedAuthor = children(feed, "author").length > 0;
  if (!hasRel(feed, "self")) errors.push("kanał bez odsyłacza rel=self");
  const ids = new Set();
  let newest = "";
  for (const entry of children(feed, "entry")) {
    const result = entryErrors(entry, feedAuthor, ids);
    errors.push(...result.errors);
    if (result.updated > newest) newest = result.updated;
  }
  return [...errors, ...feedUpdatedErrors(feed, newest)];
}

/** Wymagane elementy kanału RSS 2.0: channel z title, link, description; item z guid. */
function rssErrors(xml) {
  const channel = parse(xml, { lowerCaseTagName: false }).querySelector("rss > channel");
  if (!channel) return ["brak elementu channel"];
  const errors = ["title", "link", "description"].filter((tag) => children(channel, tag).length === 0).map((tag) => `kanał bez elementu ${tag}`);
  const guids = new Set();
  for (const item of children(channel, "item")) {
    const guid = children(item, "guid")[0]?.text.trim() ?? "";
    if (!guid) errors.push("pozycja bez guid");
    if (guids.has(guid)) errors.push(`powtórzony guid ${guid}`);
    guids.add(guid);
  }
  return errors;
}

const wellFormed = (path) => {
  const result = spawnSync("xmllint", ["--noout", path], { encoding: "utf8" });
  return result.status === 0 ? [] : [`xmllint: ${result.stderr.trim().split("\n")[0]}`];
};

const dist = distDirectory();
const errors = [];
const atomPath = join(dist, "blog/atom.xml");
const rssPath = join(dist, "blog/rss.xml");
for (const path of [atomPath, rssPath]) if (!existsSync(path)) errors.push(`brak pliku ${path.replace(`${dist}/`, "")}`);
if (!errors.length) {
  errors.push(...wellFormed(atomPath).map((error) => `atom.xml: ${error}`), ...wellFormed(rssPath).map((error) => `rss.xml: ${error}`));
  if (!errors.length) {
    const atom = readFileSync(atomPath, "utf8");
    const rss = readFileSync(rssPath, "utf8");
    errors.push(...atomErrors(atom).map((error) => `atom.xml: ${error}`), ...rssErrors(rss).map((error) => `rss.xml: ${error}`));
    const contentPath = join(inputsDirectory, "content.json");
    if (existsSync(contentPath)) {
      const blog = readJson(contentPath).items.filter((item) => item.kind === "blog");
      const atomIds = [...atom.matchAll(/<entry>[\s\S]*?<id>([^<]+)<\/id>/g)].map((match) => match[1]);
      if (atomIds.length !== Math.min(blog.length, 50)) errors.push(`atom.xml: wpisów ${atomIds.length}, a pozycji bloga ${blog.length}`);
      const rssIds = [...rss.matchAll(/<guid[^>]*>([^<]+)<\/guid>/g)].map((match) => match[1]);
      if (atomIds.join("|") !== rssIds.join("|")) errors.push("atom.xml i rss.xml mają różne identyfikatory wpisów");
    }
  }
}
finish("feeds-valid", errors, "Atom i RSS bloga poprawne, te same identyfikatory wpisów w obu kanałach");

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
