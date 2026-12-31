// Fuso orario del computer, usato come valore iniziale. / Computer time zone, used as the initial value.
const zone = document.getElementById("timezone");
if (zone) zone.value = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
