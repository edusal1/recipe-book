/* Daily Schedule plans. One entry per day, keyed by date (YYYY-MM-DD).
   Each item: time "HH:MM" (24-hour), optional end "HH:MM", title, optional note,
   kind = me | study | work | exam | gym | meal (sets the color).
   To update: add or replace the day's entry and push to main. */
window.PLANS = {
  "2026-12-07": {
    note: "Final exam at 4 PM",
    items: [
      { time: "09:00", end: "10:00", title: "Wake up and get ready", kind: "me" },
      { time: "10:00", end: "12:00", title: "Study", note: "Review for the 4 PM final", kind: "study" },
      { time: "12:30", title: "Clock in", note: "Work 12:30 to 3:30", kind: "work" },
      { time: "13:00", end: "15:00", title: "Study at work", note: "An hour or two when it's slow", kind: "study" },
      { time: "15:30", title: "Clock out", kind: "work" },
      { time: "16:00", end: "17:00", title: "Final exam", kind: "exam" },
      { time: "17:00", end: "18:00", title: "Head home and unwind", note: "Eat, rest a bit", kind: "me" },
      { time: "18:00", end: "20:00", title: "Study", kind: "study" },
      { time: "20:00", title: "Done for the day", kind: "me" }
    ]
  }
};
