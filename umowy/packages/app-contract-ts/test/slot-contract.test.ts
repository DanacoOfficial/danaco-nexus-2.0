import { defineSlotContract } from "../src/testing/index.js";
import { referenceHarness } from "./reference-slot.js";
import { exampleScenarios } from "./slot-scenarios.js";

defineSlotContract(referenceHarness(), exampleScenarios());
