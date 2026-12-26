/* Compatibility shim: the shared film engine lives in film.js. */
(function () {
  if (window.FILM_CONFIG) return;
  window.FILM_CONFIG = {
    keys: [
      [0.0, 0],
      [0.6, 2],
      [1.8, 29],
      [2.3, 31],
      [3.5, 59],
      [4.0, 62],
      [5.0, 89],
      [5.9, 89],
    ],
    windows: [
      { inn: -0.2, inTo: 0.0, outFrom: 0.92, outTo: 1.28 },
      { inn: 1.68, inTo: 1.96, outFrom: 2.38, outTo: 2.68 },
      { inn: 3.38, inTo: 3.66, outFrom: 4.08, outTo: 4.38 },
    ],
    focus: [
      [0.0, 0.78],
      [1.8, 0.78],
      [2.3, 0.65],
      [3.5, 0.65],
      [4.0, 0.72],
      [5.0, 0.72],
      [5.9, 0.5],
    ],
    dissolveFrom: 5,
    dissolveTo: 5.9,
    shopScroll: 5.55,
  };
})();
