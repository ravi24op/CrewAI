"""Side-by-side itinerary comparison. Works without keys or network requests."""
import re
from datetime import date, datetime, time, timedelta

import streamlit as st

DAY = re.compile(r"^\s*(?:[-•]\s*)?(?:\*\*)?(?P<day>(?:Day\s+\d+|\d{1,2}\s+[A-Za-z]{3,9}|[A-Za-z]{3,9}\s+\d{1,2}|\d{4}-\d{2}-\d{2})(?:\s+(?:morning|night|evening))?)(?:\*\*)?\s*[:–—-]\s*(?P<text>.*)$", re.I)
DIST = re.compile(r"(\d+(?:\.\d+)?)\s*(?:[–-]\s*(\d+(?:\.\d+)?)\s*)?km\b", re.I)
DURATION = re.compile(r"(\d+(?:\.\d+)?)\s*(?:[–-]\s*(\d+(?:\.\d+)?)\s*)?(hours?|hrs?|h|minutes?|mins?)\b", re.I)
MODES = {"Bus": r"\bbus\b", "Car/cab": r"\b(?:cab|taxi|car|drive)\b",
         "On foot": r"\b(?:walk|hike|trek|on foot)\b", "Train": r"\btrain\b"}
PRIORITIES = {
    "Hiking & walks": r"\b(?:hike|trek|waterfall|walk)\b",
    "Snow & skiing": r"\b(?:snow|ski|skiing)\b",
    "Nightlife": r"\b(?:rave|psytrance|party|nightlife)\b",
    "Quiet time": r"\b(?:quiet|relax|riverside|stream|chai)\b",
}
RISK = re.compile(r"\b(?:if|weather|possible|unconfirmed|optional|confirm|closed|subject to|depends)\b", re.I)

DEMO = (
    ("Kasol + Jibhi", """Dec 29 night: Delhi → Kasol overnight bus | ~505 km | 12.5–14 hours
Dec 30: Kasol → Tosh by cab | ~20 km | 1 hour each way
Enjoy mountain views and chai; possible snow. If the road is not clear, walk by the river in Chalal instead.
Dec 31: Kasol → Malana trailhead by cab | ~25 km | 1 hour each way
Malana uphill hike | ~3 km | 1–2 hours each way, if the trail is open and visitors are allowed.
Kasol → Katagla by cab | ~3 km | 15 minutes each way
Psytrance rave in Katagla. Confirm the late-night pickup.
Jan 1: Kasol → Jibhi by cab | ~85 km | 3–4 hours
Quiet evening by the stream.
Jan 2 night: Jibhi waterfall walk, or Shoja for possible snow if the road is clear.
Jibhi → Delhi overnight bus including feeder | ~514 km | 13–15 hours
Jan 3: Arrive in Delhi. Confirm the bus drop-off and allow time to reach the airport."""),
    ("Rishikesh + Auli", """Dec 29 night: Delhi → Rishikesh by car | ~240 km | 5.5–7 hours
Dec 30: Ganga ghats and cafés in Rishikesh.
Dec 31: Rishikesh → Shivpuri camp by cab | ~17 km | 45–60 minutes
New Year at the riverside camp.
Jan 1: Shivpuri → Joshimath by car | ~240 km | 8–10 hours
Jan 2: Joshimath → Auli by cab | ~13 km | 45–60 minutes
Snow and skiing if weather and access allow. Stay in Auli.
Jan 3: Auli → Delhi by car | ~515 km | 12–15 hours
Long hill drive to Delhi. Confirm winter road conditions before committing."""),
)


def metric_range(pattern, line, duration=False, round_trip=True):
    """Read explicit quantities only, preserving ranges instead of guessing."""
    values = []
    for match in pattern.finditer(line):
        low, high = float(match[1]), float(match[2] or match[1])
        if duration and match[3].lower().startswith("m"):
            low, high = low / 60, high / 60
        values.append(tuple(sorted((low, high))))
    if not values:
        return None
    multiplier = 2 if round_trip and re.search(r"\beach way\b", line, re.I) else 1
    return tuple(sum(pair[i] for pair in values) * multiplier for i in (0, 1))


def parse_itinerary(raw):
    days, legs, flags = [], [], []
    for raw_line in raw.splitlines():
        line = raw_line.strip().strip("*").strip()
        if not line:
            continue
        match = DAY.match(line)
        if match:
            day, detail = match["day"], match["text"].strip()
            if not days or days[-1][0] != day:
                days.append((day, []))
        else:
            detail = line
            if not days:
                days.append(("Undated notes", []))
        if not detail:
            continue
        days[-1][1].append(detail)
        distance = metric_range(DIST, detail)
        hours = metric_range(DURATION, detail, duration=True)
        modes = [mode for mode, pattern in MODES.items() if re.search(pattern, detail, re.I)]
        route = bool(re.search(r"→|\s->\s", detail))
        optional = bool(re.search(r"\b(?:optional|instead|or)\b", detail, re.I))
        if route or (modes and (distance or hours)):
            legs.append({"day": days[-1][0], "detail": detail, "mode": " / ".join(modes) or "Unspecified",
                         "distance": distance, "hours": hours,
                         "one_way_hours": metric_range(DURATION, detail, duration=True, round_trip=False),
                         "optional": optional})
        if RISK.search(detail):
            flags.append(detail)
    return days, legs, list(dict.fromkeys(flags))


def total(legs, field):
    return aggregate([leg[field] for leg in legs if leg[field] is not None and not leg["optional"]])


def aggregate(values):
    return tuple(sum(v[i] for v in values) for i in (0, 1)) if values else None


def value_label(value, unit):
    if value is None:
        return "Not provided"
    low, high = (f"{x:,.1f}".rstrip("0").rstrip(".") for x in value)
    return f"{low}{'–' + high if high != low else ''} {unit}"


def fit_arrival(arrival, cutoff, transfer_minutes):
    if not cutoff or not arrival:
        return "Not assessed", None
    slack = int((cutoff - arrival - timedelta(minutes=transfer_minutes)).total_seconds() // 60)
    return ("Misses deadline" if slack < 0 else "Tight" if slack < 60 else "Has buffer"), slack


def cost_per_person(per_person, shared, party):
    return per_person + shared / party


def ride_limit_check(legs, limit):
    motorized = [leg for leg in legs if not leg["optional"] and leg["mode"] != "On foot"]
    measured = [leg["one_way_hours"] for leg in motorized if leg["one_way_hours"]]
    if any(low > limit for low, _ in measured):
        return "fail", "A listed ride exceeds your maximum."
    if any(high > limit for _, high in measured):
        return "unknown", "A listed ride may exceed your maximum."
    if not motorized or len(measured) != len(motorized):
        return "unknown", "Some ride durations are missing."
    return "pass", "Listed rides fit your maximum."


def checks_for_option(arrival_result, deadline, cost, budget, legs, ride_limit):
    checks = []
    if deadline:
        _, slack = arrival_result
        state = "unknown" if slack is None else "fail" if slack < 0 else "pass"
        message = {"unknown": "Return arrival not entered.", "fail": "Return misses your deadline.",
                   "pass": "Return fits your deadline."}[state]
        if arrival_result[0] == "Tight":
            message = "Return fits on paper, with under an hour of buffer."
        checks.append((state, message))
    if budget:
        state = "unknown" if cost is None else "fail" if cost > budget else "pass"
        checks.append((state, {"unknown": "Cost estimate not entered.", "fail": "Over your per-person budget.",
                               "pass": "Within your per-person budget."}[state]))
    if ride_limit:
        checks.append(ride_limit_check(legs, ride_limit))
    return checks


def recommendation(scores, arrivals, deadline, selected, checks=None):
    """Apply hard limits before scoring experience preferences."""
    if checks is None:
        checks = [checks_for_option(a, deadline, None, 0, [], 0) for a in arrivals]
    passing = [i for i, results in enumerate(checks) if all(s == "pass" for s, _ in results)]
    if not passing:
        if all(any(s == "fail" for s, _ in results) for results in checks):
            return None, "Neither option fits all your limits. Adjust a plan before booking."
        return None, "No option can be recommended yet. Check the missing estimates or uncertain rides below."
    if len(passing) == 1:
        i = passing[0]
        other = "the other misses at least one" if any(s == "fail" for s, _ in checks[1-i]) else "the other still needs checking"
        if arrivals[i][0] == "Tight":
            return i, f"This option fits your limits on paper, but leaves under an hour for the return deadline; {other}."
        return i, f"This option fits your stated limits; {other}."
    if deadline and arrivals[0][0] != arrivals[1][0]:
        i = 0 if arrivals[0][0] == "Has buffer" else 1
        return i, "Both fit on paper. This option leaves at least an hour after the transfer; the other is tight."
    if not selected or scores[0] == scores[1]:
        return None, "No clear winner on the selected priorities. Compare costs, travel legs and daily experiences."
    i = 0 if scores[0] > scores[1] else 1
    return i, f"Matches {scores[i]} of {len(selected)} selected priorities versus {scores[1-i]} in the other plan."


def set_demo():
    st.session_state.cmp_demo = True
    st.session_state.cmp_party = 4
    st.session_state.cmp_currency = "INR"
    st.session_state.cmp_budget = 10000
    st.session_state.cmp_ride_limit = 0.0
    for i, (title, raw) in enumerate(DEMO):
        st.session_state[f"cmp_name_{i}"] = title
        st.session_state[f"cmp_raw_{i}"] = raw
        st.session_state[f"cmp_arrives_{i}"] = True
        st.session_state[f"cmp_date_{i}"] = date(2027, 1, 3)
        st.session_state[f"cmp_time_{i}"] = (time(12, 0), time(19, 0))[i]
        st.session_state[f"cmp_transfer_{i}"] = 60
        st.session_state[f"cmp_cost_known_{i}"] = True
        st.session_state[f"cmp_individual_{i}"] = (5500, 3800)[i]
        st.session_state[f"cmp_shared_{i}"] = (14400, 28000)[i]
    st.session_state.cmp_has_deadline = True
    st.session_state.cmp_deadline_date = date(2027, 1, 3)
    st.session_state.cmp_deadline_time = time(16, 0)
    st.session_state.cmp_priority = ["Hiking & walks", "Nightlife"]


def mark_custom():
    if st.session_state.get("cmp_demo"):
        # Never reuse the demo’s default arrival/deadline for pasted plans.
        st.session_state.cmp_has_deadline = False
        st.session_state.cmp_budget = 0
        for i in range(2):
            st.session_state[f"cmp_arrives_{i}"] = False
            st.session_state[f"cmp_cost_known_{i}"] = False
            st.session_state[f"cmp_individual_{i}"] = 0
            st.session_state[f"cmp_shared_{i}"] = 0
    st.session_state.cmp_demo = False


def clear_plans():
    mark_custom()
    st.session_state.cmp_has_deadline = False
    st.session_state.cmp_priority = []
    st.session_state.cmp_party = 2
    st.session_state.cmp_budget = 0
    st.session_state.cmp_ride_limit = 0.0
    for i in range(2):
        st.session_state[f"cmp_name_{i}"] = f"Option {'AB'[i]}"
        st.session_state[f"cmp_raw_{i}"] = ""
        st.session_state[f"cmp_arrives_{i}"] = False
        st.session_state[f"cmp_cost_known_{i}"] = False
        st.session_state[f"cmp_individual_{i}"] = 0
        st.session_state[f"cmp_shared_{i}"] = 0


def text_line(value):
    # Streamlit plain text prevents pasted links, remote images, and markup from rendering.
    st.text(value, width="stretch")


def render_compare():
    if "cmp_raw_0" not in st.session_state:
        set_demo()
    elif "cmp_party" not in st.session_state and st.session_state.get("cmp_demo"):
        set_demo()
    st.markdown("""
    <div style="padding:1.55rem 1.7rem;margin:.6rem 0 1.3rem;border-radius:18px;background:linear-gradient(116deg,#10213c,#164653);color:#fff">
      <div style="font-size:.78rem;letter-spacing:.16em;text-transform:uppercase;color:#a7f3dd;font-weight:700">VacAIgent / Decision Dashboard</div>
      <div style="font-size:2.05rem;line-height:1.16;font-weight:750;margin:.45rem 0">Compare two trips</div>
      <div style="color:#e1edf6">See how the routes, experiences and return plans stack up before you book.</div>
    </div>
    """, unsafe_allow_html=True)
    with st.container(horizontal=True):
        st.button("Load Kasol vs. Auli demo", on_click=set_demo, icon=":material/route:")
        st.button("Start blank", on_click=clear_plans, icon=":material/edit_note:")
    if st.session_state.get("cmp_demo"):
        st.caption("Example only · costs and travel times are illustrative · no live checks")

    st.session_state.setdefault("cmp_party", 2)
    with st.container(border=True):
        st.subheader("Traveler brief", anchor=False)
        group_col, currency_col, budget_col, ride_col = st.columns(4)
        party = group_col.number_input("Travelers", 1, 50, key="cmp_party")
        currency = currency_col.selectbox("Currency", ("INR", "USD", "EUR", "GBP", "AUD", "CAD"),
                                        key="cmp_currency", help="Use this currency for both plans. No conversion.")
        budget = budget_col.number_input("Budget per person", 0, 1000000, step=100, key="cmp_budget",
                                         help="Set to 0 if you don’t want a budget limit.")
        ride_limit = ride_col.number_input("Max hours per ride", 0.0, 48.0, step=0.5, key="cmp_ride_limit",
                                            help="Set to 0 for no limit. Travel legs need durations to check this.")
        selected = st.multiselect("What matters most?", list(PRIORITIES), key="cmp_priority")
    symbols = {"INR": "₹", "USD": "US$", "EUR": "€", "GBP": "£", "AUD": "A$", "CAD": "C$"}
    def money(value):
        amount = f"{value:,.2f}".rstrip("0").rstrip(".")
        return f"{symbols[currency]}{amount}"

    with st.expander("Itineraries, costs & return times", expanded=True):
        st.caption("Paste both plans. For best results start days with a date (e.g. Dec 29:) and put one travel leg per line. Add km and hours where known.")
        names, raws, arr, transfers, costs = [], [], [], [], []
        for i, col in enumerate(st.columns(2)):
            with col:
                names.append(st.text_input(f"Option {'AB'[i]} name", key=f"cmp_name_{i}", max_chars=80,
                                           on_change=mark_custom).strip() or f"Option {'AB'[i]}")
                raws.append(st.text_area(f"Option {'AB'[i]} itinerary", height=155, max_chars=9000,
                                         key=f"cmp_raw_{i}", on_change=mark_custom))
                cost_known = st.checkbox(f"Enter estimated costs ({'AB'[i]})", key=f"cmp_cost_known_{i}")
                if cost_known:
                    indiv_col, shared_col = st.columns(2)
                    individual = indiv_col.number_input(f"Per traveler ({currency})", 0, 1000000, step=100,
                                                        key=f"cmp_individual_{i}", help="Tickets, meals and individual expenses.")
                    shared = shared_col.number_input(f"Shared by group ({currency})", 0, 10000000, step=100,
                                                    key=f"cmp_shared_{i}", help="Total for shared stays, cabs and similar costs.")
                    costs.append(cost_per_person(individual, shared, party))
                else:
                    costs.append(None)
                known = st.checkbox(f"Set estimated city arrival ({'AB'[i]})", key=f"cmp_arrives_{i}")
                if known:
                    d_col, t_col = st.columns(2)
                    d = d_col.date_input("Arrival date", key=f"cmp_date_{i}", min_value=date(2020, 1, 1),
                                         max_value=date(2040, 12, 31))
                    t = t_col.time_input("Arrival time", key=f"cmp_time_{i}", step=timedelta(minutes=15))
                    arr.append(datetime.combine(d, t))
                    transfers.append(st.number_input("Onward transfer (minutes)", min_value=0, max_value=480,
                                                     step=15, key=f"cmp_transfer_{i}"))
                else:
                    arr.append(None)
                    transfers.append(0)
        deadline = None
        if st.checkbox("Use a hard arrival deadline", key="cmp_has_deadline"):
            d_col, t_col = st.columns(2)
            d = d_col.date_input("Deadline date", key="cmp_deadline_date", min_value=date(2020, 1, 1),
                                 max_value=date(2040, 12, 31))
            t = t_col.time_input("Deadline time", key="cmp_deadline_time", step=timedelta(minutes=15))
            deadline = datetime.combine(d, t)
            st.caption("Use your required airport arrival time, not the flight departure time. Enter all times in the same local time zone.")
    if any(not raw.strip() for raw in raws):
        st.info("Enter both itineraries to compare them.")
        return

    parsed = [parse_itinerary(raw) for raw in raws]
    matches = [[label for label, pattern in PRIORITIES.items() if re.search(pattern, raw, re.I)]
               for raw in raws]
    scores = [sum(p in fit for p in selected) for fit in matches]
    arrival_results = [fit_arrival(a, deadline, t) for a, t in zip(arr, transfers)]
    option_checks = [checks_for_option(arrival_results[i], deadline, costs[i], budget, parsed[i][1], ride_limit)
                     for i in range(2)]
    winner, reason = recommendation(scores, arrival_results, deadline, selected, option_checks)
    if winner is None:
        st.info(reason, icon=":material/info:")
    else:
        st.success("Recommended: " + names[winner] + ". " + reason, icon=":material/insights:")
    st.caption("Priority matches come from words in the itineraries; they indicate what’s mentioned, not what is guaranteed.")

    for i, col in enumerate(st.columns(2)):
        with col, st.container(border=True):
            st.caption(f"OPTION {'AB'[i]}")
            text_line(names[i])
            days, legs, flags = parsed[i]
            a, b = st.columns(2)
            motorized = [leg for leg in legs if leg["mode"] in {"Bus", "Car/cab", "Train"}]
            a.metric("Listed motorized travel", value_label(total(motorized, "hours"), "h"))
            b.metric("Listed distance", value_label(total(legs, "distance"), "km"))
            foot = total([leg for leg in legs if leg["mode"] == "On foot"], "hours")
            st.caption(f"Walking time: {value_label(foot, 'h')} · {len(legs)} recognized legs")
            status, slack = arrival_results[i]
            if slack is not None:
                label = "buffer" if slack >= 0 else "late"
                st.metric("Return deadline", status, f"{abs(slack) // 60}h {abs(slack) % 60:02d}m {label}",
                          delta_color="off")
            else:
                st.metric("Return deadline", status)
            if costs[i] is not None:
                st.metric("Estimated cost per person", money(costs[i]))
                st.caption(f"{money(costs[i] * party)} group total · {party} traveler{'s' if party != 1 else ''}")
            elif budget:
                st.metric("Estimated cost per person", "Not entered")
            if option_checks[i]:
                st.caption("Your limits")
                for state, explanation in option_checks[i]:
                    text_line({"pass": "✓ ", "fail": "✗ ", "unknown": "? "}[state] + explanation)
            st.caption("Experiences mentioned")
            text_line(" · ".join(matches[i]) if matches[i] else "No experience tags detected.")
    st.caption("Totals use only quantified, recognized legs; lines marked optional or alternate are excluded. Travel times can exceed the estimates.")

    st.subheader("Travel legs", anchor=False)
    for i, col in enumerate(st.columns(2)):
        with col, st.container(border=True):
            text_line(names[i])
            rows = [{"Day": leg["day"], "Mode": leg["mode"], "Distance": value_label(leg["distance"], "km"),
                     "Time": value_label(leg["hours"], "h"), "Leg / notes": leg["detail"]}
                    for leg in parsed[i][1]]
            if rows:
                st.dataframe(rows, hide_index=True, width="stretch",
                             column_order=("Day", "Mode", "Distance", "Time", "Leg / notes"))
            else:
                st.caption("No travel legs detected. Add routes with arrows or a mode with km/hours.")

    st.subheader("Day by day", anchor=False)
    for i, col in enumerate(st.columns(2)):
        with col, st.container(border=True):
            text_line(names[i])
            for day, details in parsed[i][0]:
                with st.expander(day):
                    for line in details:
                        text_line(line)
    st.subheader("Check before booking", anchor=False)
    for i, col in enumerate(st.columns(2)):
        with col, st.container(border=True):
            text_line(names[i])
            for flag in parsed[i][2]:
                text_line("• " + flag)
            if not parsed[i][2]:
                st.caption("No explicit conditions detected. Check pickups, road access and timings yourself.")
    st.caption("Comparison runs locally in this app session. It does not request travel data, send pasted plans to an AI provider, or make any booking.")
