import { describe, expect, it } from "vitest";
import { isVideo } from "./media.js";

describe("isVideo", () => {
  it.each([
    ["video/mp4", "a.bin"],
    ["application/octet-stream", "film.MOV"],
    ["", "klip.webm"],
    ["", "nagranie.mkv"],
  ])("rozpoznaje wideo (%s, %s)", (mime, name) => {
    expect(isVideo(mime, name)).toBe(true);
  });

  it.each([
    ["audio/mpeg", "a.mp3"],
    ["image/png", "zdjecie.png"],
    ["", "mp4"],
    ["", "film.mp4.txt"],
  ])("odrzuca niewideo (%s, %s)", (mime, name) => {
    expect(isVideo(mime, name)).toBe(false);
  });
});
