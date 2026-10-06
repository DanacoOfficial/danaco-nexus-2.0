import { ChatClient, type ConnectionState } from "@nexus/chat-protocol";
import { useEffect, useState } from "react";
import manifest from "../package.json" with { type: "json" };
import { App } from "./app.tsx";
import { gatewayUrl } from "./gateway-url.ts";

export function Root() {
  const [state, setState] = useState<ConnectionState>("closed");
  useEffect(() => {
    const client = new ChatClient(
      { url: gatewayUrl(window.location), client: { name: manifest.name, version: manifest.version } },
      { onFrame: () => undefined, onState: setState },
    );
    client.connect();
    return () => client.close();
  }, []);
  return <App state={state} />;
}
