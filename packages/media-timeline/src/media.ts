/** Czy plik wygląda na wideo (po typie MIME lub rozszerzeniu). */
export function isVideo(mime: string, name: string): boolean {
  return mime.startsWith("video/") || /\.(mp4|mov|mkv|webm|avi)$/i.test(name);
}
