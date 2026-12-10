/** In the systray: the button that turns "What is this?" on and off. */

import { addSystray, Component, useService, useSharedState } from "./odoo";

export class InfoSystray extends Component {
    static template = "screen_info.Systray";

    setup() {
        this.info = useService("screen_info");
        this.points = useSharedState(useService("screen_point").state); // redrawn when a mode is turned on or off
    }

    toggle() {
        this.info.toggle();
    }
}

addSystray("screen_info", InfoSystray, 31);
