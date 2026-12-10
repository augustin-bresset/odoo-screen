/**
 * What remarking draws above the page besides the mode itself (the band,
 * the outline and the panel are drawn by screen_point): where a remark
 * points after "Go there", and the word that says a remark was sent.
 */

import { addMainComponent, Component, useService, useSharedState } from "./odoo";
import { RemarkSpot } from "./remark_spot";

export class RemarkOverlay extends Component {
    static template = "screen_remark.Overlay";
    static components = { RemarkSpot };

    setup() {
        this.remarks = useService("screen_remark");
        this.state = useSharedState(this.remarks.state);
        this.points = useSharedState(useService("screen_point").state);
    }
}

addMainComponent("ScreenRemarkOverlay", RemarkOverlay);
