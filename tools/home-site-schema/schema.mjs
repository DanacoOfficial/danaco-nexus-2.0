// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/home-site-schema/schema.mjs
// Responsibility:   Implements schema.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

// Walidator podzbioru JSON Schema używanego w kontraktach witryny; nowe słowa kluczowe dopisuj razem z testem.
const types = {
  string: (v) => typeof v === "string",
  integer: (v) => Number.isInteger(v),
  object: (v) => v !== null && typeof v === "object" && !Array.isArray(v),
  array: Array.isArray,
};

function stringErrors(schema, value, path) {
  const errors = [];
  if (schema.pattern && !new RegExp(schema.pattern).test(value)) errors.push(`${path}: niezgodne ze wzorcem ${schema.pattern}`);
  if (schema.minLength !== undefined && value.length < schema.minLength) errors.push(`${path}: za krótkie`);
  return errors;
}

function arrayErrors(schema, value, path) {
  const errors = [];
  if (schema.minItems !== undefined && value.length < schema.minItems) errors.push(`${path}: za mało elementów`);
  if (schema.items) value.forEach((el, i) => errors.push(...validate(schema.items, el, `${path}[${i}]`)));
  return errors;
}

function objectErrors(schema, value, path) {
  const errors = [];
  for (const key of schema.required ?? []) {
    if (!(key in value)) errors.push(`${path}: brak pola ${key}`);
  }
  const properties = schema.properties ?? {};
  for (const [key, subschema] of Object.entries(properties)) {
    if (key in value) errors.push(...validate(subschema, value[key], `${path}.${key}`));
  }
  if (schema.additionalProperties === false) {
    for (const key of Object.keys(value)) {
      if (!(key in properties)) errors.push(`${path}: nieznane pole ${key}`);
    }
  }
  return errors;
}

function numberErrors(schema, value, path) {
  return schema.minimum !== undefined && value < schema.minimum ? [`${path}: poniżej minimum ${schema.minimum}`] : [];
}

function valueErrors(schema, value, path) {
  if (typeof value === "string") return stringErrors(schema, value, path);
  if (typeof value === "number") return numberErrors(schema, value, path);
  if (Array.isArray(value)) return arrayErrors(schema, value, path);
  if (types.object(value)) return objectErrors(schema, value, path);
  return [];
}

export function validate(schema, value, path = "$") {
  if (schema.type && !types[schema.type](value)) {
    return [`${path}: oczekiwano typu ${schema.type}`];
  }
  const errors = [];
  if (schema.enum && !schema.enum.includes(value)) {
    errors.push(`${path}: wartość spoza listy ${schema.enum.join(", ")}`);
  }
  return [...errors, ...valueErrors(schema, value, path)];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
