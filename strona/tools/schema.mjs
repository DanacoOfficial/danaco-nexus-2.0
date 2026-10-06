// Walidator podzbioru JSON Schema używanego w kontraktach witryny; nowe słowa kluczowe dopisuj razem z testem.
const types = {
  string: (v) => typeof v === "string",
  integer: (v) => Number.isInteger(v),
  object: (v) => v !== null && typeof v === "object" && !Array.isArray(v),
  array: Array.isArray,
};

export function validate(schema, value, path = "$") {
  const errors = [];
  if (schema.type && !types[schema.type](value)) {
    return [`${path}: oczekiwano typu ${schema.type}`];
  }
  if (schema.enum && !schema.enum.includes(value)) {
    errors.push(`${path}: wartość spoza listy ${schema.enum.join(", ")}`);
  }
  if (typeof value === "string") {
    if (schema.pattern && !new RegExp(schema.pattern).test(value)) errors.push(`${path}: niezgodne ze wzorcem ${schema.pattern}`);
    if (schema.minLength !== undefined && value.length < schema.minLength) errors.push(`${path}: za krótkie`);
  }
  if (typeof value === "number" && schema.minimum !== undefined && value < schema.minimum) {
    errors.push(`${path}: poniżej minimum ${schema.minimum}`);
  }
  if (Array.isArray(value)) {
    if (schema.minItems !== undefined && value.length < schema.minItems) errors.push(`${path}: za mało elementów`);
    if (schema.items) value.forEach((el, i) => errors.push(...validate(schema.items, el, `${path}[${i}]`)));
  }
  if (types.object(value)) {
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
  }
  return errors;
}
