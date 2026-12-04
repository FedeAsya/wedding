/* ==========================================================================
   EDIT THIS FILE to change what the site says.  Everything is plain text.
   Save, refresh the page, done.  (On GitHub: open this file, click the
   pencil, edit, "Commit changes"; the site updates in about a minute.)
   ========================================================================== */
window.SITE = {
  names: { first: "Asya", joiner: "&", second: "Federico" },
  venue: "La Corte e il Sogno",
  venueLink: "https://www.acquaroli.it/location-matrimoni/la-corte-e-il-sogno",   // the venue name opens this page (looks like plain text); "" for no link
  mapsLink: "https://www.google.com/maps/search/?api=1&query=La+Corte+e+il+Sogno%2C+Via+Donatelli+3%2C+24069+Trescore+Balneario+BG%2C+Italy",   // the address opens Google Maps (looks like plain text); "" for no link
  page1Layout: "c",                 // first-page designs: "a", "b" or "c" (a without the bridge photo)
  page1Align: "center",   // design "a" only: "center" or "right" (words aligned by their right side)

  /* ---- Page 0: the welcome page ----------------------------------------- */
  welcome: "добро пожаловать, welcome, benvenutə",
  languages: [                      // the order they are shown in; "code" must match a block in "text" below
    { code: "ru", label: "Русский" },
    { code: "en", label: "English" },
    { code: "it", label: "Italiano" }
  ],
  defaultLanguage: "en",            // first visit: the browser's language if the site has it, otherwise this one

  countdownTo: "2027-06-13T00:00:00+02:00",   // the wedding day; page 3 counts the days to it by the calendar in Italy

  /* Effects: set to false to switch one off. */
  effects: {
    intro: true,          // the bouquet on the welcome page is embroidered little by little
    crochetNames: false   // true = names look stitched in yarn (Ana chose plain)
  },

  /* ---- The words, once per language -------------------------------------- */
  text: {
    en: {
      tagline: "",                  // an extra line under the names; leave "" for none
      weekday: "Sunday,",
      date: "June 13, 2027",
      place: "Bergamo (Italy)",
      street: "Via Donatelli 3, Trescore Balneario",
      paragraphs: [                 // page 2: one entry per paragraph
        "We're so looking forward to being together in Italy next June!",
        "We're still working out the details of the wedding day, and we'll share them here over the coming months.",
        "We'd love to share our Bergamo with you and spend some extra time together, so we're planning a few outings and get-togethers in the days leading up to the wedding. We'll tell you more soon!",
        "In the meantime, if you're already planning your trip and have any questions about getting here, where to stay, or what to visit, just get in touch."
      ],
      countdownTitle: "See you in Bergamo!",
      days: { one: "day", other: "days" }        // the word under the number of days
    },
    ru: {
      tagline: "",
      weekday: "Воскресенье,",
      date: "13 июня 2027",
      place: "Бергамо (Италия)",
      street: "Via Donatelli 3, Trescore Balneario",
      paragraphs: [
        "С нетерпением ждём июня, когда мы все соберёмся вместе в Италии!",
        "Мы ещё продумываем детали свадебного дня и постепенно будем добавлять сюда всю информацию.",
        "Нам очень хочется показать вам наш Бергамо и провести побольше времени вместе, поэтому мы планируем несколько прогулок, поездок и встреч в дни перед свадьбой.",
        "А пока, если вы уже планируете поездку и у вас есть вопросы о том, как добраться, где остановиться или что посмотреть, пишите нам!"
      ],
      countdownTitle: "До встречи в Бергамо!",
      days: { one: "день", few: "дня", many: "дней", other: "дня" }   // 1 день, 2 дня, 5 дней
    },
    it: {
      tagline: "",
      weekday: "Domenica",
      date: "13 giugno 2027",
      place: "Bergamo",
      street: "Via Donatelli 3, Trescore Balneario",
      paragraphs: [
        "Non vediamo l'ora di ritrovarci tutti insieme in Italia il prossimo giugno!",
        "Un po' alla volta troverete qui tutte le informazioni sulla giornata e sulla festa.",
        "Ci piacerebbe approfittare dell'occasione per farvi conoscere un po' della nostra Bergamo e trascorrere qualche giorno insieme. Stiamo pensando di organizzare qualche gita e altri momenti da condividere nei giorni che precedono il matrimonio. Vi racconteremo presto cosa abbiamo in mente!",
        "Nel frattempo, se state già organizzando il viaggio e avete domande su come arrivare, dove alloggiare o cosa visitare, scriveteci pure."
      ],
      countdownTitle: "Ci vediamo a Bergamo!",
      days: { one: "giorno", other: "giorni" }
    }
  }
};
