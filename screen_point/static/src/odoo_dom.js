/**
 * The names Odoo writes in its pages, in one place: every class and every
 * attribute of Odoo (and of Bootstrap, which Odoo draws with) the modules
 * look for is named here, and nowhere else. Written for Odoo 20.
 *
 * At a version jump of Odoo, this file is the one to read again; the
 * canary of the browser tests (tools/e2e/test_odoo_dom.py) tries every
 * export on the screens of the probe and names the ones that match
 * nothing any more. Where two names are given for one thing ("a, b"), each
 * is tried.
 *
 * Plain selectors, nothing imported. What is not Odoo's (a tag, a role,
 * the module's own classes, `data-remark`) stays where it is used.
 */

// --- Screens -------------------------------------------------------------------

export const ACTION_MANAGER = ".o_action_manager"; // where screens are, also under a dialog
export const ACTION = ".o_action"; // one screen
export const SCREEN = `${ACTION_MANAGER} > ${ACTION}`; // the screen shown, under the dialogs
// The screens Odoo draws itself (a form, a list, a board): there a label is tied to its field.
export const VIEW = ".o_view_controller";
export const LAST_BREADCRUMB = ".o_last_breadcrumb_item"; // the title of the screen, in the path at the top

// --- The top bar ---------------------------------------------------------------

export const NAVBAR = ".o_main_navbar";
export const MENUS = ".o_menu_sections"; // the menus of the app, in the bar
export const MENU = "[data-menu-xmlid]";

// --- Windows -------------------------------------------------------------------

export const DIALOG = ".o_dialog";
export const MODAL = ".modal"; // Bootstrap's: a screen may draw one without Odoo's dialog
export const MODAL_CONTENT = ".modal-content"; // the box a person sees of a window
export const MODAL_TITLE = ".modal-title";
export const BOLD = ".fw-bold"; // Bootstrap's: the title of a window drawn without a heading

// --- Forms ---------------------------------------------------------------------

export const FIELD = ".o_field_widget[name]";
export const FORM = ".o_form_renderer, .o_form_view";
export const FORM_LABEL = ".o_form_label";
export const LABEL_CELL = ".o_wrap_label"; // in a group, the cell that holds the label of a field
export const INPUT_CELL = ".o_wrap_input"; // and the one that holds the field
export const GROUP = ".o_inner_group, .o_group";
export const GROUP_ROW = ".o_inner_group > div"; // the rows of a group are not drawn alike in every version
export const SECTION = ".o_horizontal_separator"; // the title of a group: written in the view, never a value
export const NOTEBOOK = ".o_notebook";
export const TAB = ".o_notebook_headers .nav-link";
export const TAB_OPEN = `${TAB}.active`;
export const TAB_PAGE = ".tab-pane";
export const NAMED_BUTTON = "button[name]"; // a button of a view: its name is the method or the action
export const STAT_TEXT = ".o_stat_text"; // the words of a stat button; `.o_stat_value` beside is a count
export const ICON = ".fa, .oi"; // marks drawn in a label: not its words

// --- Lists and boards ----------------------------------------------------------

export const LIST = ".o_list_renderer";
export const BOARD = ".o_kanban_renderer";
export const COLUMN = "th[data-name]";
export const LIST_CELL = `${LIST} td[name]`;
export const ROW_SELECTOR = ".o_list_record_selector"; // the box that selects a line

// --- The parts of a screen that have no name of their own ----------------------

export const SEARCH = ".o_searchview";
export const SEARCH_PANEL = ".o_search_panel";
export const USER_MENU = ".o_user_menu";
export const COMPANY_MENU = ".o_switch_company_menu";
export const CHATTER = ".o-mail-Chatter"; // of the module mail, read in its source
export const PAGER = ".o_pager";
export const BREADCRUMB = ".o_breadcrumb";
export const ROW = "tr.o_data_row";
export const GROUP_HEADER = "tr.o_group_header";
export const TOTALS = `${LIST} tfoot`;
export const CARD = ".o_kanban_record:not(.o_kanban_ghost)";
export const BOARD_COLUMN = ".o_kanban_header";

// --- What is not a field: the buttons, the menus, the messages -----------------

export const BUTTON_LIKE = ".btn"; // Bootstrap's
export const NAV = ".nav";
export const DROPDOWN = ".dropdown-menu";
export const NAV_OPEN = ".nav-link.active"; // a tab open, of a notebook or of any Bootstrap nav
export const ALERT = ".alert";
export const NOTIFICATION = ".o_notification";

// --- By name -------------------------------------------------------------------

const quoted = (name) => CSS.escape(name);

/** The field of this name (the last of a path: `amount` for `line_ids.amount`). */
export function fieldNamed(name) {
    return `.o_field_widget[name="${quoted(name)}"]`;
}

/** The header of the column of this name, in a table. */
export function headerNamed(name) {
    return `thead th[data-name="${quoted(name)}"]`;
}

/** The header and the cells of the column of this name. */
export function columnNamed(name) {
    return `th[data-name="${quoted(name)}"], ${LIST} td[name="${quoted(name)}"]`;
}

export function buttonNamed(name) {
    return `button[name="${quoted(name)}"]`;
}

/** The tab of the page of this name, when the view names it. */
export function tabNamed(name) {
    return `${TAB}[name="${quoted(name)}"]`;
}

export function menuNamed(xmlid) {
    return `[data-menu-xmlid="${quoted(xmlid)}"]`;
}
