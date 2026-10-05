import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { getJson, InsecureUrlError, postForm, requireSafeUrl } from "../src/http-transport.js";

let server: Server;
let url: string;

beforeAll(async () => {
  server = createServer(async (request, response) => {
    const chunks: Buffer[] = [];
    for await (const chunk of request) chunks.push(chunk as Buffer);
    const form = Object.fromEntries(new URLSearchParams(Buffer.concat(chunks).toString()));
    response.setHeader("Content-Type", "application/json");
    response.end(JSON.stringify(request.method === "POST" ? form : { keys: [] }));
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  url = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
});

afterAll(() => {
  server.close();
});

describe("transport HTTP", () => {
  it.each(["http://identity.example/jwks", "ftp://127.0.0.1/x", "file:///etc/passwd"])(
    "odrzuca niebezpieczny adres %s",
    (candidate) => {
      expect(() => requireSafeUrl(candidate)).toThrow(InsecureUrlError);
    },
  );

  it.each(["https://identity.example/jwks", "http://127.0.0.1:1/x", "http://localhost/x"])(
    "przyjmuje adres %s",
    (candidate) => {
      expect(() => requireSafeUrl(candidate)).not.toThrow();
    },
  );

  it("pobiera JSON i wysyła formularz", async () => {
    expect(await getJson(url)).toEqual({ keys: [] });
    expect(await postForm(url, { grant_type: "client_credentials" })).toEqual({ grant_type: "client_credentials" });
  });
});
