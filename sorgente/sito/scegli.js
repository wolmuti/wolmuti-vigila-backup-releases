"use strict";
const lingue = ["it", "en", "fr", "pt", "es"];
const chiesta = new URLSearchParams(location.search).get("lingua");
const l = lingue.includes(chiesta) ? chiesta : navigator.languages.map((x) => x.slice(0, 2)).find((x) => lingue.includes(x)) || "en";
location.replace(l + "-index.html");
