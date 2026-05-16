import DOMPurify from "dompurify";

const ALLOWED_TAGS = ["p", "strong", "em", "ul", "li", "br"];

export function sanitizePersonalNote(html: string): string {
  return DOMPurify.sanitize(html, {
    ALLOWED_TAGS,
    ALLOWED_ATTR: [],
    USE_PROFILES: { html: true },
  });
}
