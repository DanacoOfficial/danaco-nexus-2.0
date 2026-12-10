// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/cloud-web/tests/format.test.ts
// Responsibility:   Implements format.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { draftError } from "../src/components/share-dialog/share-dialog.tsx";
import { crumbsOf, formatBytes, formatDate, joinPath, nameError, parentOf } from "../src/format.ts";
import { formatRoute, parseRoute } from "../src/route.ts";
import { loginUrl } from "../src/session.ts";

describe("formatowanie", () => {
  it("zapisuje rozmiary w jednostkach dwójkowych", () => {
    expect(formatBytes(0)).toBe("0 B");
    expect(formatBytes(1536)).toBe("1,5 KB");
    expect(formatBytes(50 * 1024 * 1024)).toBe("50 MB");
  });

  it("zwraca pusty tekst dla niepoprawnej daty", () => {
    expect(formatDate("nie-data")).toBe("");
    expect(formatDate("2026-01-02T10:00:00Z")).toMatch(/2026/);
  });

  it("łączy i dzieli ścieżki", () => {
    expect(joinPath("/", "a")).toBe("/a");
    expect(joinPath("/a", "b")).toBe("/a/b");
    expect(parentOf("/a/b")).toBe("/a");
    expect(parentOf("/a")).toBe("/");
    expect(crumbsOf("/a/b").map((crumb) => crumb.path)).toEqual(["/", "/a", "/a/b"]);
  });

  it("sprawdza nazwy elementów", () => {
    expect(nameError(" ")).toBe("Podaj nazwę.");
    expect(nameError("..")).toBe("Ta nazwa jest zarezerwowana.");
    expect(nameError("a/b")).toMatch(/nie może zawierać/);
    expect(nameError("x".repeat(251))).toMatch(/250/);
    expect(nameError("Raport 2026")).toBeUndefined();
  });

  it("sprawdza hasło i datę ważności linku", () => {
    expect(draftError("krótkie", "", "2026-12-10")).toMatch(/8 znaków/);
    expect(draftError("", "31.01.2027", "2026-12-10")).toMatch(/RRRR-MM-DD/);
    expect(draftError("", "2026-12-10", "2026-12-10")).toMatch(/późniejsza/);
    expect(draftError("długiehasło", "2027-01-31", "2026-12-10")).toBeUndefined();
  });
});

describe("adresy widoków", () => {
  it("odczytuje i zapisuje fragment adresu", () => {
    expect(parseRoute("")).toEqual({ view: "files", path: "/" });
    expect(parseRoute("#/trash")).toEqual({ view: "trash" });
    expect(parseRoute("#/sync")).toEqual({ view: "sync" });
    expect(parseRoute("#/files/Zdj%C4%99cia/2026")).toEqual({ view: "files", path: "/Zdjęcia/2026" });
    expect(parseRoute("#/files/%E0%A4%A")).toEqual({ view: "files", path: "/" });
    expect(formatRoute({ view: "files", path: "/Zdjęcia/a b" })).toBe("#/files/Zdj%C4%99cia/a%20b");
    expect(formatRoute({ view: "files", path: "/" })).toBe("#/files");
    expect(formatRoute({ view: "trash" })).toBe("#/trash");
  });

  it("buduje adres logowania z powrotem do bieżącego widoku", () => {
    expect(loginUrl({ pathname: "/", search: "", hash: "#/trash" })).toBe("/api/cloud/v1/auth/login?return_to=%2F%23%2Ftrash");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
