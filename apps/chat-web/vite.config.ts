// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/chat-web/vite.config.ts
// Responsibility:   Implements vite.config.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const API_ORIGIN = process.env["DANACO_NEXUS_2_CHAT_API_ORIGIN"] ?? "http://127.0.0.1:9350";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api/chat/v1": { target: API_ORIGIN, ws: true } } },
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
