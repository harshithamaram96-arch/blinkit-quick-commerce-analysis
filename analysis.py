from generate_data import build_dataset
data = build_dataset()

DAY_PARTS = ["Morning", "Afternoon", "Evening", "Late night"]
CLUSTER_NAMES = [row["cluster_name"] for row in data["clusters"]]
CATEGORY_NAMES = [row["category_name"] for row in data["categories"]]


def day_part(hour):
    if hour <= 10:
        return "Morning"
    elif hour <= 15:
        return "Afternoon"
    elif hour <= 20:
        return "Evening"
    else:
        return "Late night"


def segment_stats(rows):
    n = len(rows)
    if n == 0:
        return (0, 0.0, 0.0, 0.0, None)
    compliant = sum(1 for row in rows if row["delivery_minutes"] <= 10)
    mean_delivery = sum(row["delivery_minutes"] for row in rows) / n
    variance = sum((row["delivery_minutes"] - mean_delivery) ** 2 for row in rows) / n
    frequencies = {}
    for row in rows:
        value = row["delivery_minutes"]
        frequencies[value] = frequencies.get(value, 0) + 1
    highest_frequency = max(frequencies.values())
    mode = min(value for value, count in frequencies.items() if count == highest_frequency)
    return (n, 100.0 * compliant / n, mean_delivery, variance ** 0.5, mode)


def mean_value(rows, field):
    return sum(row[field] for row in rows) / len(rows) if rows else 0.0


def late_count(rows):
    count = 0
    for row in rows:
        if row["delivery_minutes"] > 10:
            count += 1
    return count


def print_segment_table(title, groups, keys):
    print("\n" + title)
    print("{0:<34} {1:>7} {2:>13} {3:>17} {4:>13} {5:>6}".format(
        "segment", "orders", "compliance %", "mean delivery", "std dev", "mode"))
    for key in keys:
        stats = segment_stats(groups[key])
        print("{0:<34} {1:>7} {2:>13.1f} {3:>17.2f} {4:>13.2f} {5:>6}".format(
            key, stats[0], stats[1], stats[2], stats[3], stats[4] if stats[4] is not None else "-"))


def stats_for_weeks(rows, weeks):
    selected = [row for row in rows if row["order_week"] in weeks]
    stats = segment_stats(selected)
    return stats[0], stats[1]


print("DAY-PART BOUNDARIES")
for hour in [6, 10, 11, 15, 16, 20, 21, 23]:
    print("hour {0}: {1}".format(hour, day_part(hour)))

day_part_mismatches = 0
for order in data["orders"]:
    if order["day_part"] != day_part(order["order_hour"]):
        day_part_mismatches += 1
print("stored day_part mismatches: {0}".format(day_part_mismatches))

cluster_lookup = {}
for cluster in data["clusters"]:
    cluster_lookup[cluster["cluster_id"]] = (cluster["cluster_name"], cluster["city"])

store_lookup = {}
for store in data["dark_stores"]:
    cluster_name, city = cluster_lookup[store["cluster_id"]]
    store_lookup[store["store_id"]] = (store["store_name"], cluster_name, city)

category_lookup = {category["category_id"]: category["category_name"] for category in data["categories"]}
stores_with_orders = set()
for order in data["orders"]:
    stores_with_orders.add(order["store_id"])

print("\nSTORES WITH NO ORDERS")
for store in data["dark_stores"]:
    if store["store_id"] not in stores_with_orders:
        print("{0}: {1} ({2}, {3})".format(
            store["store_id"], store_lookup[store["store_id"]][0],
            store_lookup[store["store_id"]][1], store_lookup[store["store_id"]][2]))
print("total orders loaded: {0}".format(len(data["orders"])))

all_stats = segment_stats(data["orders"])
print("\nALL-ORDER STATISTICS")
print("segment_stats: {0}".format(all_stats))
flag_disagreements = sum(
    1 for order in data["orders"]
    if (1 if order["delivery_minutes"] <= 10 else 0) != order["within_10_min"])
print("computed compliant flag disagreements: {0}".format(flag_disagreements))
print("all-order mean pick minutes: {0:.2f}".format(mean_value(data["orders"], "pick_minutes")))
print("all-order mean ride minutes: {0:.2f}".format(mean_value(data["orders"], "ride_minutes")))

hour_groups = {}
cluster_groups = {}
category_groups = {}
day_part_groups = {}
for order in data["orders"]:
    hour_groups.setdefault(order["order_hour"], []).append(order)
    cluster_name = store_lookup[order["store_id"]][1]
    cluster_groups.setdefault(cluster_name, []).append(order)
    category_name = category_lookup[order["category_id"]]
    category_groups.setdefault(category_name, []).append(order)
    day_part_groups.setdefault(order["day_part"], []).append(order)

print_segment_table("BY HOUR", hour_groups, sorted(hour_groups))
qualifying_hours = [hour for hour in hour_groups if len(hour_groups[hour]) >= 100]
lowest_hour = min(qualifying_hours, key=lambda hour: (segment_stats(hour_groups[hour])[1], hour))
highest_hour = max(qualifying_hours, key=lambda hour: (segment_stats(hour_groups[hour])[1], -hour))
print("qualifying-hour extremes (n >= 100): lowest={0} ({1:.1f}%), highest={2} ({3:.1f}%)".format(
    lowest_hour, segment_stats(hour_groups[lowest_hour])[1],
    highest_hour, segment_stats(hour_groups[highest_hour])[1]))
print_segment_table("BY CLUSTER", cluster_groups, CLUSTER_NAMES)
print_segment_table("BY CATEGORY", category_groups, CATEGORY_NAMES)
print_segment_table("BY DAY PART", day_part_groups, DAY_PARTS)

cell_groups = {}
for cluster_name in CLUSTER_NAMES:
    for part in DAY_PARTS:
        cell_groups[(cluster_name, part)] = []
for order in data["orders"]:
    cluster_name = store_lookup[order["store_id"]][1]
    cell_groups[(cluster_name, order["day_part"])].append(order)

cell_keys = [(cluster_name, part) for cluster_name in CLUSTER_NAMES for part in DAY_PARTS]
print("\nALL 32 CLUSTER-DAY-PART CELLS")
print("{0:<34} {1:<12} {2:>7} {3:>13} {4:>17} {5:>13} {6:>6} {7:>10}".format(
    "cluster", "day part", "orders", "compliance %", "mean delivery", "std dev", "mode", "qualifies"))
for key in cell_keys:
    stats = segment_stats(cell_groups[key])
    qualifies = "yes" if stats[0] >= 100 else "no"
    print("{0:<34} {1:<12} {2:>7} {3:>13.1f} {4:>17.2f} {5:>13.2f} {6:>6} {7:>10}".format(
        key[0], key[1], stats[0], stats[1], stats[2], stats[3],
        stats[4] if stats[4] is not None else "-", qualifies))

qualifying_cells = [key for key in cell_keys if len(cell_groups[key]) >= 100]
print("qualifying cells (n >= 100): {0}".format(len(qualifying_cells)))
day_part_order = {part: index for index, part in enumerate(DAY_PARTS)}
remaining = list(qualifying_cells)
bottleneck_cells = []
for rank in range(1, 4):
    chosen = min(
        remaining,
        key=lambda key: (segment_stats(cell_groups[key])[1],
                         key[0], day_part_order[key[1]])
    )
    remaining.remove(chosen)
    bottleneck_cells.append(chosen)
    rows = cell_groups[chosen]
    stats = segment_stats(rows)
    print("bottleneck rank {0}: {1} | {2} | orders={3} | compliance={4:.1f}% | late_orders={5}".format(
        rank, chosen[0], chosen[1], stats[0], stats[1], late_count(rows)))

nonqualifying_cells = [key for key in cell_keys if len(cell_groups[key]) < 100]
worst_nonqualifying = min(
    nonqualifying_cells,
    key=lambda key: (segment_stats(cell_groups[key])[1], key[0], day_part_order[key[1]])
)
print("worst nonqualifying cell: {0} | {1} | orders={2} | compliance={3:.1f}%".format(
    worst_nonqualifying[0], worst_nonqualifying[1],
    segment_stats(cell_groups[worst_nonqualifying])[0],
    segment_stats(cell_groups[worst_nonqualifying])[1]))

all_late_orders = late_count(data["orders"])
print("all late orders: {0}".format(all_late_orders))
for key in bottleneck_cells:
    count_late = late_count(cell_groups[key])
    print("late-order share {0} | {1}: {2}/{3} = {4:.1f}%".format(
        key[0], key[1], count_late, all_late_orders, 100.0 * count_late / all_late_orders))

print("\nSTAGE AND CATEGORY DIAGNOSIS")
overall_pick_mean = mean_value(data["orders"], "pick_minutes")
overall_ride_mean = mean_value(data["orders"], "ride_minutes")
for key in bottleneck_cells:
    rows = cell_groups[key]
    pick_mean = mean_value(rows, "pick_minutes")
    ride_mean = mean_value(rows, "ride_minutes")
    pick_excess = pick_mean - overall_pick_mean
    ride_excess = ride_mean - overall_ride_mean
    if pick_excess >= 0.5 and pick_excess > ride_excess:
        stage = "picking"
    elif ride_excess >= 0.5 and ride_excess > pick_excess:
        stage = "riding"
    else:
        stage = "neither"
    print("{0} | {1}: mean_pick={2:.2f} (excess {3:+.2f}), mean_ride={4:.2f} (excess {5:+.2f}), stage={6}".format(
        key[0], key[1], pick_mean, pick_excess, ride_mean, ride_excess, stage))

    cell_compliance = segment_stats(rows)[1]
    qualifying_categories = []
    for category_name in CATEGORY_NAMES:
        category_rows = [row for row in rows
                         if category_lookup[row["category_id"]] == category_name]
        if len(category_rows) >= 20:
            category_compliance = segment_stats(category_rows)[1]
            gap = cell_compliance - category_compliance
            qualifying_categories.append((category_name, category_rows, category_compliance, gap))
            print("  category {0}: orders={1}, compliance={2:.1f}%, gap={3:.1f} pp".format(
                category_name, len(category_rows), category_compliance, gap))
    category_drivers = [item for item in qualifying_categories if item[3] >= 20.0]
    print("  category-driven: {0}".format("yes" if category_drivers else "no"))
    for category_name, category_rows, category_compliance, gap in category_drivers:
        other_rows = [row for row in rows
                      if category_lookup[row["category_id"]] != category_name]
        print("  category comparison {0}: category mean pick={1:.2f}; other orders mean pick={2:.2f}".format(
            category_name, mean_value(category_rows, "pick_minutes"),
            mean_value(other_rows, "pick_minutes")))

print("\nOUTSIDE-BOTTLENECK BASELINE")
bottleneck_set = set(bottleneck_cells)
outside_orders = [
    order for order in data["orders"]
    if (store_lookup[order["store_id"]][1], order["day_part"]) not in bottleneck_set
]
outside_stats = segment_stats(outside_orders)
print("outside bottleneck cells: orders={0}, compliance={1:.1f}%".format(
    outside_stats[0], outside_stats[1]))
print("expected gain formula baseline B = outside compliance = {0:.1f}%".format(outside_stats[1]))
for key in bottleneck_cells:
    stats = segment_stats(cell_groups[key])
    gain = stats[0] * (outside_stats[1] - stats[1]) / 100.0
    print("target gain {0} | {1}: {2} * ({3:.4f} - {4:.4f}) / 100 = {5:.2f} orders, rounded {6}".format(
        key[0], key[1], stats[0], outside_stats[1], stats[1], gain, round(gain)))

print("\nFRESH PRODUCE HYPOTHESIS FUNCTION (outside Koramangala-HSR Afternoon)")
fresh_rows = []
other_category_rows = []
for order in data["orders"]:
    cluster_name = store_lookup[order["store_id"]][1]
    if cluster_name == "Koramangala-HSR" and order["day_part"] == "Afternoon":
        continue
    if category_lookup[order["category_id"]] == "Fresh Produce":
        fresh_rows.append(order)
    else:
        other_category_rows.append(order)
for label, rows in [("Fresh Produce", fresh_rows), ("All other categories", other_category_rows)]:
    stats = segment_stats(rows)
    print("{0}: orders={1}, compliance={2:.1f}%".format(label, stats[0], stats[1]))
fresh_difference = segment_stats(other_category_rows)[1] - segment_stats(fresh_rows)[1]
print("Fresh Produce compliance deficit: {0:.1f} percentage points".format(fresh_difference))

print("\nCITY WEEKLY COMPLIANCE (Python data for C8)")
print("{0:<12} {1:>5} {2:>7} {3:>13}".format(
    "city", "week", "orders", "compliance %"))
for city in sorted(set(cluster["city"] for cluster in data["clusters"])):
    city_cluster_names = set(cluster["cluster_name"] for cluster in data["clusters"]
                             if cluster["city"] == city)
    city_rows = [
        order for order in data["orders"]
        if store_lookup[order["store_id"]][1] in city_cluster_names
    ]
    for week in range(1, 9):
        weekly_rows = [order for order in city_rows if order["order_week"] == week]
        stats = segment_stats(weekly_rows)
        print("{0:<12} {1:>5} {2:>7} {3:>13.1f}".format(
            city, week, stats[0], stats[1]))

print("\nCITY WEEKLY TREND (weeks 1-2 versus weeks 7-8)")
for city in sorted(set(cluster["city"] for cluster in data["clusters"])):
    city_cluster_names = set(cluster["cluster_name"] for cluster in data["clusters"]
                             if cluster["city"] == city)
    city_rows = [
        order for order in data["orders"]
        if store_lookup[order["store_id"]][1] in city_cluster_names
    ]
    city_outside_rows = [
        order for order in city_rows
        if (store_lookup[order["store_id"]][1], order["day_part"]) not in bottleneck_set
    ]
    falls = {}
    for label, rows in [("all", city_rows), ("outside bottlenecks", city_outside_rows)]:
        early_count, early_compliance = stats_for_weeks(rows, {1, 2})
        late_count_weeks, late_compliance = stats_for_weeks(rows, {7, 8})
        fall = early_compliance - late_compliance
        falls[label] = fall
        print("{0} | {1}: weeks 1-2 orders={2}, compliance={3:.1f}%; weeks 7-8 orders={4}, compliance={5:.1f}%; fall={6:.1f} pp".format(
            city, label, early_count, early_compliance,
            late_count_weeks, late_compliance, fall))
    print("{0} | fall removed when bottleneck cells are excluded: {1:.1f} pp".format(
        city, falls["all"] - falls["outside bottlenecks"]))
