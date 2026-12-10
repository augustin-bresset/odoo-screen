/**
 * What the module takes from OWL and from the web client of Odoo, in one
 * place: the other files import from here, never from "@odoo/owl" or
 * "@web/...". Written for Odoo 20 (OWL 3).
 *
 * Nearly all of it is what pointing takes too: it comes from the file of
 * the same name in screen_point, which is the one that changes at a version
 * jump of Odoo. Here is only what remarking needs besides.
 *
 * One exception: `_t` is imported where it is used, straight from
 * "@web/core/l10n/translation". Odoo reads that import to know which
 * module a term belongs to; it is the same in every version.
 */

export * from "@screen_point/odoo";
export { Dropdown } from "@web/core/dropdown/dropdown";
export { deserializeDateTime, formatDateTime } from "@web/core/l10n/dates";
