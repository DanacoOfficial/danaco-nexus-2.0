export const GATEWAY_PATH = "/api/chat/v1/ws";

export function gatewayUrl(location: Pick<Location, "protocol" | "host">): string {
  const scheme = location.protocol === "https:" ? "wss:" : "ws:";
  return `${scheme}//${location.host}${GATEWAY_PATH}`;
}
