import { cx, type BaseProps } from "../types.ts";

export interface AvatarProps extends BaseProps {
  /** Imię i nazwisko albo nazwa; z niej powstają inicjały i tekst alternatywny. */
  name: string;
  /** Adres obrazu; bez niego pokazywane są inicjały. */
  src?: string | null;
  size?: "sm" | "md" | "lg";
}

const MAX_INITIALS = 2;

/** Inicjały z pierwszych liter kolejnych słów nazwy (maks. dwie). */
export function initialsOf(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, MAX_INITIALS)
    .map((word) => Array.from(word)[0]?.toLocaleUpperCase() ?? "")
    .join("");
}

export function Avatar({ name, src, size = "md", className, ...rest }: AvatarProps) {
  return (
    <span className={cx("nx-avatar", className)} data-size={size} {...rest}>
      {src ? (
        <img className="nx-avatar__image" src={src} alt={name} />
      ) : (
        <span role="img" aria-label={name}>
          {initialsOf(name)}
        </span>
      )}
    </span>
  );
}
