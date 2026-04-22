import { mount } from "svelte";
import UIkit from "uikit";
import Icons from "uikit/dist/js/uikit-icons";
import "uikit/dist/css/uikit.min.css";
import "./assets/styles.css";
import App from "./App.svelte";

// uk-icon="..." attributes in templates need the icon plugin registered.
UIkit.use(Icons);

const app = mount(App, {
    target: document.getElementById("app")!,
});

export default app;
