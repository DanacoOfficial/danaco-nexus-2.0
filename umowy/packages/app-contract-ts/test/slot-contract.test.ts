// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { defineSlotContract } from "../src/testing/index.js";
import { referenceHarness } from "./reference-slot.js";
import { exampleScenarios } from "./slot-scenarios.js";

defineSlotContract(referenceHarness(), exampleScenarios());
