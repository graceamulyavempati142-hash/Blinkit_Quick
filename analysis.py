from generate_data import build_dataset
data = build_dataset()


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
    delivery = [row["delivery_minutes"] for row in rows]
    compliant = sum(1 for value in delivery if value <= 10)
    mean_delivery = sum(delivery) / n
    variance = sum((value - mean_delivery) ** 2 for value in delivery) / n
    std_dev = variance ** 0.5
    frequencies = {}
    for value in delivery:
        frequencies[value] = frequencies.get(value, 0) + 1
    highest_frequency = max(frequencies.values())
    mode = min(value for value, count in frequencies.items() if count == highest_frequency)
    return (n, round(100.0 * compliant / n, 1), round(mean_delivery, 2),
            round(std_dev, 2), mode)


def mean_of(rows, field):
    return sum(row[field] for row in rows) / len(rows) if rows else 0.0


def compliance_of(rows):
    return 100.0 * sum(1 for row in rows if row["delivery_minutes"] <= 10) / len(rows) if rows else 0.0


def print_segment_table(title, groups):
    print("\n" + title)
    print("segment | orders | compliance_pct | mean_delivery | std_dev | mode")
    for key in sorted(groups):
        n, comp, mean, sd, mode = segment_stats(groups[key])
        print("{} | {} | {:.1f} | {:.2f} | {:.2f} | {}".format(key, n, comp, mean, sd, mode))


orders = data["orders"]
clusters = {row["cluster_id"]: row for row in data["clusters"]}
stores = {row["store_id"]: row for row in data["dark_stores"]}
categories = {row["category_id"]: row["category_name"] for row in data["categories"]}
store_lookup = {}
for store in data["dark_stores"]:
    cluster = clusters[store["cluster_id"]]
    store_lookup[store["store_id"]] = (store["store_name"], cluster["cluster_name"], cluster["city"])

print("PART B TASK 1 - DAY PART BOUNDARIES")
for hour in [6, 10, 11, 15, 16, 20, 21, 23]:
    print("hour {}: {}".format(hour, day_part(hour)))
mismatches = sum(1 for row in orders if row["day_part"] != day_part(row["order_hour"]))
print("stored day_part mismatches: {}".format(mismatches))

print("\nPART B TASK 2 - LOOK-UPS AND STORES WITH NO ORDERS")
active_store_ids = set()
for row in orders:
    active_store_ids.add(row["store_id"])
for store_id, details in sorted(store_lookup.items()):
    if store_id not in active_store_ids:
        print("{} {}".format(store_id, details))
print("total orders: {}".format(len(orders)))

print("\nPART B TASK 3 - ALL ORDER STATISTICS")
print(segment_stats(orders))
flag_disagreements = sum(
    1 for row in orders
    if (1 if row["delivery_minutes"] <= 10 else 0) != row["within_10_min"]
)
print("computed compliance flag disagreements: {}".format(flag_disagreements))

by_hour, by_cluster, by_category, by_day_part = {}, {}, {}, {}
for row in orders:
    store_name, cluster_name, city = store_lookup[row["store_id"]]
    category_name = categories[row["category_id"]]
    by_hour.setdefault(row["order_hour"], []).append(row)
    by_cluster.setdefault(cluster_name, []).append(row)
    by_category.setdefault(category_name, []).append(row)
    by_day_part.setdefault(row["day_part"], []).append(row)

print_segment_table("PART B TASK 4A - BY HOUR", by_hour)
qualified_hours = [hour for hour in by_hour if len(by_hour[hour]) >= 100]
worst_hour = min(qualified_hours, key=lambda h: compliance_of(by_hour[h]))
best_hour = max(qualified_hours, key=lambda h: compliance_of(by_hour[h]))
print("hours with >=100 orders: lowest compliance hour {} ({:.1f}%), highest compliance hour {} ({:.1f}%)".format(
    worst_hour, compliance_of(by_hour[worst_hour]), best_hour, compliance_of(by_hour[best_hour])))
print_segment_table("PART B TASK 4B - BY CLUSTER", by_cluster)
print_segment_table("PART B TASK 4C - BY CATEGORY", by_category)
print_segment_table("PART B TASK 4D - BY DAY PART", by_day_part)

cells = {}
for row in orders:
    cluster_name = store_lookup[row["store_id"]][1]
    cells.setdefault((cluster_name, row["day_part"]), []).append(row)
print("\nPART B TASK 5 - ALL 32 CLUSTER/DAY-PART CELLS")
print("cluster | day_part | orders | compliance_pct | mean_delivery | std_dev | mode")
for key in sorted(cells):
    n, comp, mean, sd, mode = segment_stats(cells[key])
    print("{} | {} | {} | {:.1f} | {:.2f} | {:.2f} | {}".format(key[0], key[1], n, comp, mean, sd, mode))
qualifying = [key for key in cells if len(cells[key]) >= 100]
print("qualifying cells: {}".format(len(qualifying)))
remaining = qualifying[:]
ranked_bottlenecks = []
for rank in range(1, 4):
    selected = min(remaining, key=lambda key: compliance_of(cells[key]))
    remaining.remove(selected)
    ranked_bottlenecks.append(selected)
    late_count = sum(1 for row in cells[selected] if row["delivery_minutes"] > 10)
    print("rank {}: {} | orders={} | compliance={:.1f}% | late_orders={}".format(
        rank, selected, len(cells[selected]), compliance_of(cells[selected]), late_count))
nonqualifying = [key for key in cells if len(cells[key]) < 100]
lowest_nonqualifying = min(nonqualifying, key=lambda key: compliance_of(cells[key]))
print("lowest non-qualifying cell: {} | orders={} | compliance={:.1f}%".format(
    lowest_nonqualifying, len(cells[lowest_nonqualifying]), compliance_of(cells[lowest_nonqualifying])))

print("\nPART B TASK 6 - PYTHON BOTTLENECK RECONCILIATION INPUT")
for key in ranked_bottlenecks:
    rows = cells[key]
    late_count = sum(1 for row in rows if row["delivery_minutes"] > 10)
    print("{} | orders={} | compliance_pct={:.1f} | late_orders={}".format(
        key, len(rows), compliance_of(rows), late_count))
print("Compare these values with C5 and C9 in README; every reconciliation row must say yes.")

all_pick_mean = mean_of(orders, "pick_minutes")
all_ride_mean = mean_of(orders, "ride_minutes")
print("\nPART B TASK 7 - STAGE AND CATEGORY DIAGNOSIS")
print("network mean pick_minutes={:.2f}; network mean ride_minutes={:.2f}".format(all_pick_mean, all_ride_mean))
for key in ranked_bottlenecks:
    rows = cells[key]
    cell_pick = mean_of(rows, "pick_minutes")
    cell_ride = mean_of(rows, "ride_minutes")
    pick_excess = cell_pick - all_pick_mean
    ride_excess = cell_ride - all_ride_mean
    if pick_excess >= 0.5 and pick_excess > ride_excess:
        stage = "picking"
    elif ride_excess >= 0.5 and ride_excess > pick_excess:
        stage = "riding"
    else:
        stage = "neither"
    print("\n{}".format(key))
    print("mean_pick={:.2f}; pick_excess={:.2f}; mean_ride={:.2f}; ride_excess={:.2f}; slow_stage={}".format(
        cell_pick, pick_excess, cell_ride, ride_excess, stage))
    cell_comp = compliance_of(rows)
    category_groups = {}
    for row in rows:
        category_groups.setdefault(categories[row["category_id"]], []).append(row)
    category_driven = False
    qualifying_category_details = []
    for category_name in sorted(category_groups):
        category_rows = category_groups[category_name]
        if len(category_rows) >= 20:
            category_comp = compliance_of(category_rows)
            gap = cell_comp - category_comp
            print("category={} | orders={} | compliance={:.1f}% | gap={:.1f} pp".format(
                category_name, len(category_rows), category_comp, gap))
            if gap >= 20.0:
                category_driven = True
                other_rows = [r for r in rows if categories[r["category_id"]] != category_name]
                qualifying_category_details.append((category_name, mean_of(category_rows, "pick_minutes"),
                                                    mean_of(other_rows, "pick_minutes")))
    print("category-driven: {}".format("yes" if category_driven else "no"))
    for category_name, cat_pick, other_pick in qualifying_category_details:
        print("category={} mean_pick={:.2f}; other_orders_mean_pick={:.2f}".format(
            category_name, cat_pick, other_pick))

print("\nPART B TASK 8 - WEEKS 1-2 VERSUS WEEKS 7-8")
for city in sorted(set(row[2] for row in store_lookup.values())):
    city_rows = [r for r in orders if store_lookup[r["store_id"]][2] == city]
    outside_rows = [r for r in city_rows if (store_lookup[r["store_id"]][1], r["day_part"]) not in ranked_bottlenecks]
    early_all = [r for r in city_rows if r["order_week"] in (1, 2)]
    late_all = [r for r in city_rows if r["order_week"] in (7, 8)]
    early_out = [r for r in outside_rows if r["order_week"] in (1, 2)]
    late_out = [r for r in outside_rows if r["order_week"] in (7, 8)]
    all_fall = compliance_of(early_all) - compliance_of(late_all)
    outside_fall = compliance_of(early_out) - compliance_of(late_out)
    print("\n{}".format(city))
    print("all orders: weeks1-2 n={} compliance={:.1f}%; weeks7-8 n={} compliance={:.1f}%; fall={:.1f} pp".format(
        len(early_all), compliance_of(early_all), len(late_all), compliance_of(late_all), all_fall))
    print("outside bottlenecks: weeks1-2 n={} compliance={:.1f}%; weeks7-8 n={} compliance={:.1f}%; fall={:.1f} pp".format(
        len(early_out), compliance_of(early_out), len(late_out), compliance_of(late_out), outside_fall))
    print("fall disappearing after removal: {:.1f} pp".format(all_fall - outside_fall))
