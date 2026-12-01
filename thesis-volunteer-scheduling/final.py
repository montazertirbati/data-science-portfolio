# -*- coding: utf-8 -*-
"""
Created on Wed Jul 23 14:20:42 2025

@author: Asus
"""


# -*- coding: utf-8 -*-
import numpy as np
from gurobipy import Model, GRB, quicksum
import pandas as pd
import math
from gekko import GEKKO

# === 1. Configuration ===
try:
    num_volunteers = int(input("Enter number of volunteers: "))
except:
    num_volunteers = 4  # fallback
    
try:
    preferred_ratio = float(input("Enter preferred availability percentage (e.g., 60 for 60%): ")) / 100
    preferred_ratio = min(max(preferred_ratio, 0.0), 1.0)  # Ensure between 0 and 1
except:
    preferred_ratio = 0.6
    
#volunteers = [f"Vol_{i+1}" for i in range(num_volunteers)]
#time_slots = [f"{h}:00" for h in range(8, 20)]
np.random.seed(42)
#data_model = "homogeneous"         # "combined"  # or "homogeneous", "heterogeneous"

# === 2. Data Generation ===
import numpy as np
import matplotlib.pyplot as plt


#num_volunteers = 4
#preferred_ratio = 0.5
volunteers = [f"Vol_{i+1}" for i in range(num_volunteers)]
days = [f"Day{i+1}" for i in range(5)]  # Monday to Friday
hours = [f"{h}:00" for h in range(8, 20)]  # 12 hours/day

time_slots = [f"{d}_{h}" for d in days for h in hours]  # total: 5 × 12 = 60

total_slots = len(time_slots)
data_model_scenarios = ["homogeneous", "heterogeneous", "combined"]
# ++++++++++++++++++++++++++++++++++++++
def generate_data(data_model, preferred_ratio):
    d_t, a_it, c_it = {}, {}, {}
    availability_count = {v: 0 for v in volunteers}
    total_slots = len(time_slots)

    # Track for minimizing overlap in heterogeneous and controlling overlap in combined
    all_if_necessary_tracker = {}

    # For 'combined': split volunteers into structured and random
    structured_group = set()
    if data_model == "combined":
        structured_group = set(np.random.choice(volunteers, size=len(volunteers) // 2, replace=False))

    for v in volunteers:
        preferred_slots = []
        if_necessary_slots = []

        if data_model == "homogeneous":
            # 1. Fixed 80% availability for all
            num_total_avail = int(0.8 * total_slots)
            avail_indices = np.random.choice(range(total_slots), size=num_total_avail, replace=False)

            # 2. Apply fixed preferred ratio
            num_pref = int(preferred_ratio * num_total_avail)
            np.random.shuffle(avail_indices)
            preferred_indices = avail_indices[:num_pref]
            remaining_indices = avail_indices[num_pref:]

            preferred_slots = [time_slots[i] for i in preferred_indices]

            # 3. High overlap but not 100%
            overlap_intensity = 0.7
            for idx in remaining_indices:
                slot = time_slots[idx]
                if (slot in all_if_necessary_tracker) or (np.random.rand() < overlap_intensity):
                    if_necessary_slots.append(slot)
                    all_if_necessary_tracker[slot] = all_if_necessary_tracker.get(slot, 0) + 1

        elif data_model == "heterogeneous":
            # 1. Random availability ratio
            avail_ratio = np.random.uniform(0.6, 0.9)
            num_total_avail = int(avail_ratio * total_slots)
            avail_indices = np.random.choice(range(total_slots), size=num_total_avail, replace=False)

            # 2. Random preferred ratio per volunteer
            preferred_ratio_v = np.random.uniform(0.3, 0.8)
           
            num_pref = int(preferred_ratio_v * num_total_avail)
            np.random.shuffle(avail_indices)
            preferred_indices = avail_indices[:num_pref]
            remaining_indices = avail_indices[num_pref:]

            preferred_slots = [time_slots[i] for i in preferred_indices]

            # 3. Low overlap: prioritize uniqueness
            for idx in remaining_indices:
                slot = time_slots[idx]
                use_prob = 1.0 / (1 + all_if_necessary_tracker.get(slot, 0))  # less-used slots preferred
                if np.random.rand() < use_prob:
                    if_necessary_slots.append(slot)
                    all_if_necessary_tracker[slot] = all_if_necessary_tracker.get(slot, 0) + 1


        elif data_model == "combined":
            if len(structured_group) == 0:
                structured_group = set(np.random.choice(volunteers, size=len(volunteers) // 2, replace=False))
            random_group = set(volunteers) - structured_group
        
            if v in structured_group:
                # ---------- STRUCTURED VOLUNTEERS ----------
                total_avail_ratio = 0.8
                num_total_avail = int(total_avail_ratio * total_slots)
        
                num_pref = int(0.6 * num_total_avail)
                num_ifn = num_total_avail - num_pref
        
                preferred_slots = []
                if_necessary_slots = []
        
                # Select slots with bias toward structured hours (10:00–16:00)
                available_indices = list(range(total_slots))
                np.random.shuffle(available_indices)
        
                for i in available_indices:
                    slot = time_slots[i]
                    hour = int(slot.split('_')[1].split(':')[0])
                    prob = 0.85 if 10 <= hour <= 15 else 0.2
        
                    if len(preferred_slots) < num_pref and np.random.rand() < prob:
                        preferred_slots.append(slot)
        
                    if len(preferred_slots) >= num_pref:
                        break
        
                # Pick if_necessary slots with moderate overlap control
                remaining_slots = list(set(time_slots) - set(preferred_slots))
                np.random.shuffle(remaining_slots)
        
                for slot in remaining_slots:
                    if len(if_necessary_slots) >= num_ifn:
                        break
                    use_prob = 0.5 / (1 + all_if_necessary_tracker.get(slot, 0)) + 0.25  # controlled overlap
                    if np.random.rand() < use_prob:
                        if_necessary_slots.append(slot)
                        all_if_necessary_tracker[slot] = all_if_necessary_tracker.get(slot, 0) + 1
        
                # Ensure minimum 50% total availability
                total_available = len(preferred_slots) + len(if_necessary_slots)
                min_total_avail = int(0.5 * total_slots)
                if total_available < min_total_avail:
                    extra_needed = min_total_avail - total_available
                    unavailable_slots = list(set(time_slots) - set(preferred_slots) - set(if_necessary_slots))
                    np.random.shuffle(unavailable_slots)
                    additional_slots = unavailable_slots[:extra_needed]
                    if_necessary_slots += additional_slots
        
            else:
                # ---------- RANDOM VOLUNTEERS ----------
                avail_ratio = np.random.uniform(0.75, 0.9)
                num_total_avail = int(avail_ratio * total_slots)
                avail_indices = np.random.choice(range(total_slots), size=num_total_avail, replace=False)
        
                preferred_ratio_v = preferred_ratio
                num_pref = int(preferred_ratio_v * num_total_avail)
                np.random.shuffle(avail_indices)
                preferred_indices = avail_indices[:num_pref]
                remaining_indices = avail_indices[num_pref:]
        
                preferred_slots = [time_slots[i] for i in preferred_indices]
        
                for idx in remaining_indices:
                    slot = time_slots[idx]
                    use_prob = 1.0 / (1 + all_if_necessary_tracker.get(slot, 0))  # favor less-used
                    if np.random.rand() < use_prob:
                        if_necessary_slots.append(slot)
                        all_if_necessary_tracker[slot] = all_if_necessary_tracker.get(slot, 0) + 1
        
                # Ensure at least 50% availability
                total_available = len(preferred_slots) + len(if_necessary_slots)
                min_total_avail = int(0.5 * total_slots)
                if total_available < min_total_avail:
                    extra_needed = min_total_avail - total_available
                    unavailable_slots = list(set(time_slots) - set(preferred_slots) - set(if_necessary_slots))
                    np.random.shuffle(unavailable_slots)
                    additional_slots = unavailable_slots[:extra_needed]
                    if_necessary_slots += additional_slots
        
            # Cap if_necessary to 60% of all slots (optional)
            max_ifn = int(0.6 * total_slots)
            if len(if_necessary_slots) > max_ifn:
                np.random.shuffle(if_necessary_slots)
                if_necessary_slots = if_necessary_slots[:max_ifn]

        
            # Ensure minimum total availability (e.g., at least 50%)
            total_available = len(preferred_slots) + len(if_necessary_slots)
            min_total_avail = int(0.5 * total_slots)
            if total_available < min_total_avail:
                extra_needed = min_total_avail - total_available
                unavailable_slots = list(set(time_slots) - set(preferred_slots) - set(if_necessary_slots))
                np.random.shuffle(unavailable_slots)
                additional_slots = unavailable_slots[:extra_needed]
                if_necessary_slots += additional_slots

        else:
            raise ValueError("Invalid data_model")

        # Final assignment per volunteer
        for t in time_slots:
            preferred = int(t in preferred_slots)
            if_necessary = int(t in if_necessary_slots)
            available = preferred or if_necessary

            a_it[v, t] = available
            c_it[v, t] = 0 if preferred else (1 if if_necessary else 0)
            availability_count[v] += available

    # Generate random demand based on availability per time slot
    for t in time_slots:
        available_this_slot = [v for v in volunteers if a_it[v, t]]
        d_t[t] = np.random.randint(1, len(available_this_slot) + 1) if available_this_slot else 0

    # Work hour limits: scaled per volunteer
    total_demand = sum(d_t.values())
    total_avail = sum(availability_count.values())
    scaling_factor = total_demand / total_avail if total_avail > 0 else 1

    work_hour_limit = {
        v: max(1, int(np.floor(availability_count[v] * scaling_factor)))
        for v in volunteers
    }

    # Ensure total supply >= demand
    while sum(work_hour_limit.values()) < total_demand:
        v_add = max(work_hour_limit, key=lambda v: availability_count[v] - work_hour_limit[v])
        if work_hour_limit[v_add] < availability_count[v_add]:
            work_hour_limit[v_add] += 1
        else:
            break

    return d_t, a_it, c_it, work_hour_limit


def plot_availability_matrix(a_it, c_it, scenario_label):
    fig, ax = plt.subplots(figsize=(12, 4))
    for i, v in enumerate(volunteers):
        for j, t in enumerate(time_slots):
            if a_it[v, t] == 0:
                color = 'lightgray'
            elif c_it[v, t] == 0:
                color = '#C8E6C9'  # preferred = سبز
            elif c_it[v, t] == 1:
                color = '#FFE0B2'  # if_necessary = نارنجی
            ax.barh(i, 1, left=j, height=0.9, color=color, edgecolor='black')

    ax.set_yticks(range(len(volunteers)))
    ax.set_yticklabels(volunteers)
    ax.set_xticks(np.arange(len(time_slots)))
    ax.set_xticklabels(time_slots, rotation=90)
    ax.set_title(f"Scenario: {scenario_label} - Availability Matrix")
    ax.grid(axis='x', linestyle='--', alpha=0.5)

    legend_elements = [
        plt.Rectangle((0, 0), 1, 1, color='#C8E6C9', edgecolor='black', label='Preferred'),
        plt.Rectangle((0, 0), 1, 1, color='#FFE0B2', edgecolor='black', label='If_Necessary'),
        plt.Rectangle((0, 0), 1, 1, color='lightgray', edgecolor='black', label='Unavailable'),
    ]
    ax.legend(handles=legend_elements, loc='upper right')
    plt.tight_layout()
    plt.show()


def print_availability_stats(a_it, c_it):
    print("\n📊 Availability Summary:")
    print("-" * 50)
    
    overlap_counter = {t: 0 for t in time_slots}

    for v in volunteers:
        total_available = 0
        preferred_count = 0
        if_necessary_count = 0
        unavailable = 0

        for t in time_slots:
            if a_it[v, t] == 0:
                unavailable += 1
            elif c_it[v, t] == 0:
                preferred_count += 1
            elif c_it[v, t] == 1:
                if_necessary_count += 1
                overlap_counter[t] += 1

        total_available = preferred_count + if_necessary_count

        print(f"{v}:")
        print(f"  - Available: {total_available} / {len(time_slots)}")
        print(f"     • Preferred     = {preferred_count} ({preferred_count / len(time_slots):.1%})")
        print(f"     • If_Necessary  = {if_necessary_count} ({if_necessary_count / len(time_slots):.1%})")
        print(f"  - Unavailable: {unavailable} ({unavailable / len(time_slots):.1%})")
        print("-" * 50)

    # Only consider slots where at least 2 volunteers mark it as if_necessary
    overlapping_slots = [count for count in overlap_counter.values() if count >= 2]
    num_overlapping_slots = len(overlapping_slots)
    avg_overlap = np.mean(overlapping_slots) if overlapping_slots else 0
    max_overlap = max(overlapping_slots) if overlapping_slots else 0

    print(f"\n🔁 If_Necessary Overlap (≥2 volunteers):")
    print(f"   • Number of Overlapping Slots: {num_overlapping_slots} / {len(time_slots)}")
    print(f"   • Average Overlap in These Slots: {avg_overlap:.2f}")
    print(f"   • Max Overlap in a Slot: {max_overlap}")




    
    
    
    
    
# === 3. Fairness Metrics ===
import numpy as np
import math
import numpy as np
import math

def gini_coefficient(values):
    values = np.array(values).flatten()
    if np.all(values == 0): return 0
    sorted_vals = np.sort(values)
    n = len(values)
    index = np.arange(1, n + 1)
    return (2 * np.sum(index * sorted_vals) / (n * np.sum(sorted_vals))) - (n + 1) / n

def jain_index(values):
    values = np.array(values)
    sum_sq = np.sum(values ** 2)
    if sum_sq == 0: return 0
    return (np.sum(values) ** 2) / (len(values) * sum_sq)

def coefficient_of_variation(values):
    values = np.array(values)
    mean = np.mean(values)
    std = np.std(values)
    return std / mean if mean != 0 else 0
def compute_preferred_nonpreferred_totals(assignment, c_it):
    preferred = {}
    nonpreferred = {}
    for v in volunteers:
        pref_count = sum((1 - c_it[v, t]) * round(assignment[v, t]) for t in time_slots)
        nonpref_count = sum(c_it[v, t] * round(assignment[v, t]) for t in time_slots)
        preferred[v] = pref_count
        nonpreferred[v] = nonpref_count
    return preferred, nonpreferred
def compute_assignment_entropy(assignment):
    person_totals = {
        v: sum(round(assignment[v, t]) for t in time_slots)
        for v in volunteers
    }
    total = sum(person_totals.values())
    entropy = 0.0
    for v in volunteers:
        p_v = person_totals[v] / total if total > 0 else 0
        if p_v > 0:
            entropy -= p_v * math.log(p_v)
    return entropy
import numpy as np
import math

def normalized_entropy(assignments_dict):
    person_totals = np.array([
        sum(assignments_dict[v, t] for t in time_slots)
        for v in volunteers
    ])
    total = person_totals.sum()
    if total == 0:
        return 0
    probs = person_totals / total
    entropy = -np.sum([p * np.log(p) for p in probs if p > 0])
    max_entropy = np.log(len(volunteers))
    return entropy / max_entropy if max_entropy > 0 else 0
def max_min_ratio(values):
    values = np.array(values)
    min_val = np.min(values)
    max_val = np.max(values)
    if min_val == 0:
        return float('inf')  # یا عدد بزرگ مثلاً 9999 برای کنترل خروجی
    return max_val / min_val

# === Helper function to compute per-person stats ===
def compute_preferred_nonpreferred_totals(assignment, c_it):
    preferred = {}
    nonpreferred = {}
    for v in volunteers:
        pref_count = sum((1 - c_it[v, t]) * round(assignment[v, t]) for t in time_slots)
        nonpref_count = sum(c_it[v, t] * round(assignment[v, t]) for t in time_slots)
        preferred[v] = pref_count
        nonpreferred[v] = nonpref_count
    return preferred, nonpreferred


def normalized_preferred_entropy(assignment, c_it):
    preferred, _ = compute_preferred_nonpreferred_totals(assignment, c_it)
    total = sum(preferred.values())
    if total == 0:
        return 0
    entropy = 0.0
    for v in volunteers:
        p_v = preferred[v] / total if total > 0 else 0
        if p_v > 0:
            entropy -= p_v * math.log(p_v)
    max_entropy = math.log(len(volunteers))
    return entropy / max_entropy if max_entropy > 0 else 0


def normalized_if_necessary_gini(assignment, c_it):
    _, nonpreferred = compute_preferred_nonpreferred_totals(assignment, c_it)
    nonpref_values = np.array([nonpreferred[v] / work_hour_limit[v] if work_hour_limit[v] > 0 else 0 for v in volunteers])
    return gini_coefficient(nonpref_values)


def jain_index_preferred(assignment, c_it):
    preferred, _ = compute_preferred_nonpreferred_totals(assignment, c_it)
    values = np.array([preferred[v] / work_hour_limit[v] if work_hour_limit[v] > 0 else 0 for v in volunteers])
    return jain_index(values)


def cv_nonpreferred_use(assignment, c_it):
    _, nonpreferred = compute_preferred_nonpreferred_totals(assignment, c_it)
    values = np.array([nonpreferred[v] / work_hour_limit[v] if work_hour_limit[v] > 0 else 0 for v in volunteers])
    return coefficient_of_variation(values)


def fairness_ratio(assignment, c_it):
    preferred, nonpreferred = compute_preferred_nonpreferred_totals(assignment, c_it)
    ratios = []
    for v in volunteers:
        pref = preferred[v] / work_hour_limit[v] if work_hour_limit[v] > 0 else 0
        nonpref = nonpreferred[v] / work_hour_limit[v] if work_hour_limit[v] > 0 else 0
        ratio = pref / (nonpref + 1e-6)  # Add small epsilon to avoid divide-by-zero
        ratios.append(ratio)
    return np.mean(ratios)  # Average fairness ratio across all volunteers
def preference_utilization_rate(assignment, c_it):
    preferred, nonpreferred = compute_preferred_nonpreferred_totals(assignment, c_it)
    pur_list = []
    for v in volunteers:
        total = preferred[v] + nonpreferred[v]
        pur = preferred[v] / total if total > 0 else 0
        pur_list.append(pur)
    return np.mean(pur_list)  # Average PUR across all volunteers

import numpy as np
import math

def compute_assignment_entropy_total(assignment):
    person_totals = {
        v: sum(round(assignment[v, t]) for t in time_slots)
        for v in volunteers
    }
    total = sum(person_totals.values())
    if total == 0:
        return 0

    entropy = 0.0
    for v in volunteers:
        p_v = person_totals[v] / total
        if p_v > 0:
            entropy -= p_v * math.log(p_v)
    return entropy


# === 4. GEKKO Entropy Model ===
def solve_entropy_with_gekko(d_t, a_it, c_it, work_hour_limit):
    m = GEKKO(remote=False)
    m.options.SOLVER = 1
    m.options.MAX_ITER = 500

    x = {(v, t): m.Var(value=0, lb=0, ub=1, integer=True) for v in volunteers for t in time_slots}

    for t in time_slots:
        m.Equation(m.sum([x[v, t] for v in volunteers]) == d_t[t])
    for v in volunteers:
        m.Equation(m.sum([x[v, t] for t in time_slots]) <= work_hour_limit[v])
        for t in time_slots:
            if not a_it[v, t]:
                m.Equation(x[v, t] == 0)

    total_assignments = m.Intermediate(m.sum([x[v, t] for v in volunteers for t in time_slots]) + 1e-6)
    entropy_terms = []
    for v in volunteers:
        person_assign = m.sum([x[v, t] for t in time_slots])
        p_v = m.Intermediate(person_assign / total_assignments)
        entropy_terms.append(m.Intermediate(-p_v * m.log(p_v + 1e-6)))
    m.Obj(m.sum(entropy_terms))
    m.solve(disp=False)

    assignment = {(v, t): round(x[v, t].value[0]) for v in volunteers for t in time_slots}
    person_totals = np.array([sum(assignment[v, t] for t in time_slots) for v in volunteers])
    missed_if_necessary = {
        v: sum(c_it[v, t] * (1 - assignment[v, t]) for t in time_slots)
        for v in volunteers
    }
    v_max_val = max(missed_if_necessary.values())
    ...
    v_min_val = min(missed_if_necessary.values())
    
    result = {
        "obj_value": m.options.OBJFCNVAL,
        "total_assignments": person_totals.sum(),
        "skipped_if_necessary": sum(missed_if_necessary.values()),
        "fairness_gap": v_max_val - v_min_val,
        "max_missed": v_max_val,
        "min_missed": v_min_val,
        "pref_entropy": normalized_preferred_entropy(current_assignment, c_it),
        "nonpref_gini": normalized_if_necessary_gini(current_assignment, c_it),
        "jain_pref": jain_index_preferred(current_assignment, c_it),
        "cv_nonpref": cv_nonpreferred_use(current_assignment, c_it),
        "fairness_ratio": fairness_ratio(current_assignment, c_it),
        "pur": preference_utilization_rate(current_assignment, c_it),
        "assignment": assignment 
    }
    return result


# === 5. Optimization Loop ===
objectives = ["MinUsedIfNecessary", "MinUsedIfNecessaryAndFairness", "MinUsedAndVarianceMissed", "MinPairwiseGapAndCost", "MaxMinIfNecessaryWithPenalty"]
final_summary = {}

data_model_scenarios = ["homogeneous", "heterogeneous", "combined"]



#-----------7.plot-------------


# =============================================================================
# 
# import matplotlib.pyplot as plt
# import numpy as np
# 
# def plot_assignment_subplots(assignments_dict, a_it, c_it, work_hour_limit, d_t, scenario_id):
#     fig, axes = plt.subplots(3, 2, figsize=(20, 12))
#     axes = axes.flatten()
#     objective_names = list(assignments_dict.keys())
# 
#     for idx, obj_name in enumerate(objective_names):
#         ax = axes[idx]
#         ax2 = ax.twinx()
#         yticks = []
# 
#         assignment = assignments_dict[obj_name]
#         ax.set_title(f"{obj_name}", fontsize=12, fontweight='bold')
# 
#         for i, v in enumerate(volunteers):
#             for j, t in enumerate(time_slots):
#                 if a_it[v, t]:
#                     color = "#C8E6C9" if c_it[v, t] == 0 else "#FFE0B2"
#                     hatch = "////" if assignment.get((v, t), 0) > 0.5 else ""
#                     ax.barh(i, 1, left=j, height=0.9, color=color, edgecolor='black', hatch=hatch)
# 
#             ax.axhline(i + 0.5, color='gray', linewidth=0.5)
#             yticks.append(i)
# 
#         ax.set_yticks(yticks)
#         ax.set_yticklabels([f"{v} ({work_hour_limit[v]})" for v in volunteers], fontsize=10)
# 
#         ax.set_xlim(-0.5, len(time_slots) + 0.5)
#         ax.set_ylim(-0.5, len(volunteers) )
#         ax.grid(axis='x', linestyle='--', color='lightgray')
#         ax.tick_params(labelsize=8)
# 
#         # ---- نمایش ساعت + روز تفکیک‌شده ---- #
#         x_labels = [t.split('_')[1] for t in time_slots]  # فقط ساعت
#         day_labels = [t.split('_')[0] for t in time_slots]
# 
#         ax.set_xticks(np.arange(len(time_slots)))
#         ax.set_xticklabels(x_labels, rotation=90, fontsize=7)
# 
#         prev_day = ''
#         for i, day in enumerate(day_labels):
#             if day != prev_day:
#                 ax.axvline(x=i, color='gray', linestyle='--', linewidth=1)
#                 ax.text(i + 0.5, -1.5, day.replace('D', 'Day '),
#                         ha='center', va='top', fontsize=8, fontweight='bold', transform=ax.transData)
#                 prev_day = day
# 
# # 
# #         # نمودار تقاضا (خط قرمز)
# #
#         demand_vals = [d_t[t] for t in time_slots]
#         step_x = np.arange(len(time_slots) + 1)
#         aligned_demand = [v - 0.5 for v in demand_vals] + [demand_vals[-1] - 0.5]
#         ax2.step(step_x, aligned_demand, where='post', color='red', linewidth=1.5)
#         ax2.set_ylim(-0.75, len(volunteers) + 0.5)
#         ax2.set_ylabel("Demand", color='red', fontsize=8)
#         ax2.tick_params(axis='y', labelcolor='red', labelsize=8)
# 
#     # راهنمای رنگ‌ها و خطوط
#     legend_elements = [
#         plt.Rectangle((0, 0), 1, 1, color='#C8E6C9', edgecolor='black', label='Preferred'),
#         plt.Rectangle((0, 0), 1, 1, color='#FFE0B2', edgecolor='black', label='If_Necessary'),
#         plt.Rectangle((0, 0), 1, 1, color='white', edgecolor='black', hatch='////', label='Assigned'),
#         plt.Line2D([0], [0], color='red', linestyle='-', label='Demand')
#     ]
#     fig.subplots_adjust(top=0.92, bottom=0.15)
#     fig.legend(
#         handles=legend_elements,
#         loc='lower center',
#         ncol=4,
#         fontsize=10,
#         bbox_to_anchor=(0.5, 0.02)
#     )
# 
#     plt.subplots_adjust(hspace=0.5)
#     fig.suptitle(f"Scenario: {scenario_id} - Assignment Comparison",
#                  fontsize=14, fontweight='bold')
# 
#     plt.show()
# =============================================================================
import matplotlib.pyplot as plt
import numpy as np

import os
import matplotlib.pyplot as plt

def plot_individual_assignments(assignments_dict, a_it, c_it, work_hour_limit, d_t, scenario_id):
    # ساخت پوشه "result" اگر وجود نداشته باشد
    os.makedirs("result", exist_ok=True)

    scenario_prefix = {
        'homogeneous': 'hom',
        'heterogeneous': 'het',
        'combined': 'com'
    }.get(scenario_id.lower(), scenario_id[:3].lower())

    # محاسبه هم‌پوشانی If_Necessary
    overlap_counter = {t: 0 for t in time_slots}
    for v in volunteers:
        for t in time_slots:
            if a_it[v, t] == 1 and c_it[v, t] == 1:
                overlap_counter[t] += 1

    overlapping_slots = [count for count in overlap_counter.values() if count >= 2]
    num_overlapping_slots = len(overlapping_slots)
    total_slots = len(time_slots)
    overlap_info = f"(Overlap: {num_overlapping_slots}/{total_slots})"

    for obj_name, assignment in assignments_dict.items():
        fig, ax = plt.subplots(figsize=(20, 6))
        yticks = []

        for i, v in enumerate(volunteers):
            for j, t in enumerate(time_slots):
                if a_it[v, t]:
                    color = "#C8E6C9" if c_it[v, t] == 0 else "#FFE0B2"
                    hatch = "////" if assignment.get((v, t), 0) > 0.5 else ""
                    ax.barh(i, 1, left=j, height=0.9, color=color, edgecolor='black', hatch=hatch)

            ax.axhline(i + 0.5, color='gray', linewidth=0.5)
            yticks.append(i)

        # لیبل‌های محور y به شکل: Vol_1 [max=14h]
        ax.set_yticks(yticks)
        ax.set_yticklabels([f"{v} [max={work_hour_limit[v]}h]" for v in volunteers], fontsize=10)

        ax.set_xlim(-0.5, len(time_slots) + 0.5)
        ax.set_ylim(-0.5, len(volunteers) + 1.5)
        ax.grid(axis='x', linestyle='--', color='lightgray')
        ax.tick_params(labelsize=8)

        # ساعت و روز
        x_labels = [t.split('_')[1] for t in time_slots]
        day_labels = [t.split('_')[0] for t in time_slots]
        ax.set_xticks(np.arange(len(time_slots)))
        ax.set_xticklabels(x_labels, rotation=90, fontsize=7)

        prev_day = ''
        for i, day in enumerate(day_labels):
            if day != prev_day:
                ax.axvline(x=i, color='gray', linestyle='--', linewidth=1)
                ax.text(i + 0.5, -1.5, day.replace('D', 'Day '),
                        ha='center', va='top', fontsize=8, fontweight='bold', transform=ax.transData)
                prev_day = day

        # نمایش تقاضا به‌صورت عدد قرمز بالای ستون‌ها
        demand_vals = [int(round(d_t[t])) for t in time_slots]
        for j, demand in enumerate(demand_vals):
            ax.text(j, len(volunteers) + 0.05,
                    str(demand),
                    ha='center', va='bottom',
                    fontsize=10, fontweight='bold', color='red')

        # توضیح اینکه این اعداد تقاضا هستند
        ax.text(-3, len(volunteers) + 0.7,
                " Numbers above bars = Demand",
                fontsize=10, fontweight='bold', color='red')

        # عنوان
        ax.set_title(f"Assignment: {obj_name} | Scenario: {scenario_id} {overlap_info}\n[max=Xh] = Max work hours per volunteer",
                     fontsize=14, fontweight='bold', pad=20)

        # راهنما پایین نمودار
        legend_elements = [
            plt.Rectangle((0, 0), 1, 1, color='#C8E6C9', edgecolor='black', label='Preferred'),
            plt.Rectangle((0, 0), 1, 1, color='#FFE0B2', edgecolor='black', label='If_Necessary'),
            plt.Rectangle((0, 0), 1, 1, color='white', edgecolor='black', hatch='////', label='Assigned'),
            plt.Line2D([0], [0], linestyle='none', marker='', color='red', label=' Demand shown above bars'),
        ]
        fig.subplots_adjust(bottom=0.25)
        fig.legend(
            handles=legend_elements,
            loc='lower center',
            ncol=4,
            fontsize=10,
            bbox_to_anchor=(0.5, 0.02)
        )

        # ذخیره تصویر با نام LaTeX-compatible
        objective_clean = obj_name.replace(f"_{scenario_id}", "")
        filename = f"{scenario_prefix}_{objective_clean}.png"
        filepath = os.path.join("result", filename)
        plt.tight_layout()
        plt.savefig(filepath, dpi=300)
        print(f"✅ Saved plot: {filepath}")

        # نمایش
        plt.show()



 


##------------scenario---------------------------------


lambda_weight = 2  # Weight for fairness penalty
scenario_data_map = {}  # برای ذخیره c_it و work_hour_limit هر سناریو

final_summary = {}
all_assignments = {}
for scenario_id in range(3):
    data_model = data_model_scenarios[scenario_id]
    print(f"\n--- Scenario {scenario_id + 1} - Data Model: {data_model} ---")
    d_t, a_it, c_it, work_hour_limit = generate_data(data_model, preferred_ratio)
    scenario_label = data_model_scenarios[scenario_id]
    scenario_data_map[data_model_scenarios[scenario_id]] = {
    "c_it": c_it.copy(),
    "work_hour_limit": work_hour_limit.copy()}

    print_availability_stats(a_it, c_it)
    plot_availability_matrix(a_it, c_it, scenario_id)
    
    #all_assignments = {}

    for obj in objectives:
        model = Model("VolunteerScheduling")
        model.setParam('OutputFlag', 0)

        x = model.addVars(volunteers, time_slots, vtype=GRB.BINARY)
        v_person = model.addVars(volunteers, vtype=GRB.INTEGER)
        v_max = model.addVar(vtype=GRB.INTEGER)
        v_min = model.addVar(vtype=GRB.INTEGER)

        for t in time_slots:
            model.addConstr(quicksum(x[v, t] for v in volunteers) == d_t[t])
        for v in volunteers:
            model.addConstr(quicksum(x[v, t] for t in time_slots) <= work_hour_limit[v])
            for t in time_slots:
                model.addConstr(x[v, t] <= a_it[v, t])
            model.addConstr(v_person[v] == quicksum(c_it[v, t] * (1 - x[v, t]) for t in time_slots))
            model.addConstr(v_max >= v_person[v])
            model.addConstr(v_min <= v_person[v])

        abs_diff = {}
        for i in volunteers:
            for j in volunteers:
                if i != j:
                    diff_var = model.addVar(vtype=GRB.CONTINUOUS)
                    model.addConstr(diff_var >= v_person[i] - v_person[j])
                    model.addConstr(diff_var >= v_person[j] - v_person[i])
                    abs_diff[i, j] = diff_var

        if obj == "MinUsedIfNecessary":
            model.setObjective(quicksum(c_it[v, t] * x[v, t] for v in volunteers for t in time_slots), GRB.MINIMIZE)

        elif obj == "MinUsedIfNecessaryAndFairness":
            model.setObjective(
                quicksum(c_it[v, t] * x[v, t] for v in volunteers for t in time_slots) +
                lambda_weight * (v_max - v_min),
                GRB.MINIMIZE
            )

        elif obj == "MinUsedAndVarianceMissed":
            avg = quicksum(v_person[v] for v in volunteers) / len(volunteers)
            fairness_term = quicksum((v_person[v] - avg) * (v_person[v] - avg) for v in volunteers)
            cost_term = quicksum(c_it[v, t] * x[v, t] for v in volunteers for t in time_slots)
        
            alpha = 0.6  
            model.setObjective(alpha * fairness_term + (1 - alpha) * cost_term, GRB.MINIMIZE)


        elif obj == "MinPairwiseGapAndCost":
            alpha = 0.6  # adjust based on your priority
            fairness_term = quicksum(abs_diff[i, j] for i in volunteers for j in volunteers if i != j)
            cost_term = quicksum(c_it[v, t] * x[v, t] for v in volunteers for t in time_slots)
        
            model.setObjective(alpha * fairness_term + (1 - alpha) * cost_term, GRB.MINIMIZE)


        elif obj == "MaxMinIfNecessaryWithPenalty":
            beta = 0.7  # adjust between 0.5 to 0.9 based on fairness vs. cost
            cost_term = quicksum(c_it[v, t] * x[v, t] for v in volunteers for t in time_slots)
            model.setObjective(beta * v_min - (1 - beta) * cost_term, GRB.MAXIMIZE)


        model.optimize()
        if model.status != GRB.OPTIMAL:
            print(f"⚠️ {obj} infeasible.")
            continue

        current_assignment = {(v, t): x[v, t].X for v in volunteers for t in time_slots}
        person_totals = np.array([sum(current_assignment[v, t] for t in time_slots) for v in volunteers])
        v_person_vals = [sum(c_it[v, t] * (1 - current_assignment[v, t]) for t in time_slots) for v in volunteers]
        min_missed_val = min(v_person_vals)
        max_missed_val = max(v_person_vals)
        fairness_gap_val = max_missed_val - min_missed_val

        final_summary[f"{obj}_{scenario_label}"] = {
            "obj_value": model.ObjVal,
            "skipped_if_necessary": sum(c_it[v, t] * (1 - current_assignment[v, t]) for v in volunteers for t in time_slots),
            "fairness_gap": fairness_gap_val,
            "max_missed": max_missed_val,
            "min_missed": min_missed_val,
            "pref_entropy": normalized_preferred_entropy(current_assignment, c_it),
            "nonpref_gini": normalized_if_necessary_gini(current_assignment, c_it),
            "jain_pref": jain_index_preferred(current_assignment, c_it),
            "cv_nonpref": cv_nonpreferred_use(current_assignment, c_it),
            "fairness_ratio": fairness_ratio(current_assignment, c_it),
            "pur": preference_utilization_rate(current_assignment, c_it)
        }



        all_assignments[f"{obj}_{scenario_label}"] = current_assignment

    # === GEKKO Entropy Model ===
    entropy_result = solve_entropy_with_gekko(d_t, a_it, c_it, work_hour_limit)
    final_summary[f"Entropy_GEKKO_{scenario_label}"] = {k: v for k, v in entropy_result.items() if k != "assignment"}
    all_assignments[f"Entropy_GEKKO_{scenario_label}"] = entropy_result["assignment"]

    # === Plot results ===
    current_assignments_subset = {
        k: v for k, v in all_assignments.items() if k.endswith(f"_{scenario_label}")
    }

    plot_individual_assignments(
    assignments_dict=current_assignments_subset,
    a_it=a_it,
    c_it=c_it,
    work_hour_limit=work_hour_limit,
    d_t=d_t,
    scenario_id=scenario_label)


    print(f"✅ Scenario {scenario_id + 1} solved.")


# === Final Report Table ===
# =============================================================================
# for k in list(final_summary.keys()):
#     if "Entropy_GEKKO" in k:
#         final_summary[k].pop("assignment", None)
# 
# if not final_summary:
#     print("🚫 No feasible results collected.")
# else:
#     df_final = pd.DataFrame.from_dict(final_summary, orient='index')
#     df_final.columns = ['Obj Value',  'Skipped If_Nec', 'Fairness Gap',
#                         'Max Missed', 'Min Missed', 'Entropy', 'Norm Entropy',
#                         'Gini', 'Jain', 'CV', 'Max/Min Ratio']
#     print("\n📋 Final Results Summary:")
#     print(df_final)
# 
# 
# 
# 
#     # table as pic
#     import matplotlib.pyplot as plt
# 
#     fig, ax = plt.subplots(figsize=(16, 6))  
#     ax.axis('off') 
#     table = ax.table(cellText=df_final.round(2).values,
#                      colLabels=df_final.columns,
#                      rowLabels=df_final.index,
#                      cellLoc='center',
#                      loc='center')
# 
#     table.auto_set_font_size(False)
#     table.set_fontsize(12)
#     table.scale(1.2, 1.2)
# 
#     plt.title("Final Summary Table", fontsize=14, pad=20)
#     plt.tight_layout()
#     plt.show()
# =============================================================================

# === Final Report Table ===
if not final_summary:
    print("🚫 No feasible results collected.")
else:
    valid_columns = ['obj_value', 'skipped_if_necessary', 'fairness_gap',
                     'max_missed', 'min_missed', "pref_entropy", "nonpref_gini",
                     "jain_pref",
                     "cv_nonpref",
                     "fairness_ratio",
                     "pur"]
    
    #  assignment و total_assignments:
    for k in final_summary:
        for col in list(final_summary[k].keys()):
            if col not in valid_columns:
                final_summary[k].pop(col)

    #  DataFrame
    df_final = pd.DataFrame.from_dict(final_summary, orient='index')
    
    df_final.columns = ['obj_value', 'skipped_if_necessary', 'fairness_gap',
                     'max_missed', 'min_missed', "pref_entropy", "nonpref_gini",
                     "jain_pref",
                     "cv_nonpref",
                     "fairness_ratio",
                     "pur"]

    print("\n📋 Final Results Summary:")
    print(df_final)

    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(16, 6))  
    ax.axis('off') 
    table = ax.table(cellText=df_final.round(2).values,
                     colLabels=df_final.columns,
                     rowLabels=df_final.index,
                     cellLoc='center',
                     loc='center')

    table.auto_set_font_size(False)
    table.set_fontsize(12)
    table.scale(1.2, 1.2)

    plt.title("Final Summary Table", fontsize=14, pad=20)
    plt.tight_layout()
    plt.show()
    
    
    


















import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Sample dataframe, replace this with your real df_final
# df_final = pd.DataFrame(...)  # <-- your real data should be here

# Map columns to direction arrows
column_mapping = {
    'obj_value': 'Obj Val',
    'skipped_if_necessary': 'Skipped ↑',
    'fairness_gap': 'Gap ↓',
    'max_missed': 'Max',
    'min_missed': 'Min',
    'pref_entropy': 'Pref Ent. ↑',
    'nonpref_gini': 'Gini ↓',
    'jain_pref': 'Jain ↑',
    'cv_nonpref': 'CV ↓',
    'fairness_ratio': 'FairRatio ↑',
    'pur': 'PUR ↑'
}

# Columns to be evaluated for best values (excluding these)
skip_bold_cols = ['obj_value', 'max_missed', 'min_missed']

# Group by scenario from row index (e.g., 'MinUsedIfNecessary_homogeneous' → 'homogeneous')
def get_scenario(row_label):
    return row_label.split('_')[-1]

df_final_formatted = df_final.copy()
fontweights = []
row_labels = []

scenarios = df_final.index.map(get_scenario).unique()
for scenario in scenarios:
    scenario_rows = df_final[df_final.index.str.endswith(scenario)]
    block_weights = []

    for col in df_final.columns:
        values = scenario_rows[col]
        if col not in skip_bold_cols:
            # Determine best: max or min depending on arrow
            best_func = np.argmax if '↑' in column_mapping[col] else np.argmin
            best_idx = best_func(values.values)
        else:
            best_idx = -1  # Do not bold

        col_weights = ['bold' if i == best_idx else 'normal' for i in range(len(values))]
        block_weights.append(col_weights)

    block_weights = np.array(block_weights).T
    fontweights.extend(block_weights.tolist())
    row_labels.extend(scenario_rows.index.tolist())

df_final_rounded = df_final.copy()
df_final_rounded = df_final_rounded.round(3)
df_final_rounded.index = row_labels

# Plot table
fig, ax = plt.subplots(figsize=(20, 10))  # افزایش سایز کلی
ax.axis('off')


# ایجاد محتوای سلول‌ها (cell_text) از df_final_rounded
cell_text = []
for i, row in enumerate(row_labels):
    row_data = [row] + df_final_rounded.loc[row].tolist()
    row_str = [f'{x:.3f}' if isinstance(x, float) else str(x) for x in row_data]
    cell_text.append(row_str)

# عنوان ستون‌ها
column_labels = ['Objective'] + [column_mapping[c] for c in df_final.columns]

# جدول
the_table = ax.table(
    cellText=cell_text,
    colLabels=column_labels,
    cellLoc='center',
    rowLoc='center',
    loc='center',
    colWidths=[0.25] + [0.08]*len(df_final.columns)  # ← ستون اول پهن‌تر
)

# تنظیم وزن فونت بهترین مقادیر
for i in range(len(cell_text)):
    for j in range(1, len(column_labels)):
        weight = fontweights[i][j - 1]
        the_table[i + 1, j].get_text().set_fontweight(weight)

# تنظیم اندازه فونت همه سلول‌ها
for key, cell in the_table.get_celld().items():
    cell.set_fontsize(11)  # افزایش اندازه فونت
    if key[1] == 0:
        cell.set_fontsize(10)  # اگر ستون اول است (Objective)، فونت کمی کوچک‌تر بشود
        cell.set_text_props(ha='left')  # چپ‌چین برای نام‌های طولانی
        cell.set_width(0.25)  # اطمینان از عرض مناسب

# Bold headers
for j in range(len(column_labels)):
    the_table[0, j].get_text().set_fontweight('bold')

# خط ضخیم بین سناریوها
prev_scenario = None
for i, label in enumerate(row_labels):
    curr_scenario = get_scenario(label)
    if prev_scenario and curr_scenario != prev_scenario:
        for j in range(len(column_labels)):
            the_table[i + 1, j].set_linewidth(2.0)
    prev_scenario = curr_scenario

plt.title("Evaluation metrics across scenarios; best value in each scenario is bold.\n"
          "Arrows indicate whether higher (↑) or lower (↓) is preferred.",
          fontsize=14, pad=20)

plt.tight_layout()
plt.show()




#----------------------------------------------------------------------------------------------
#---------------------------------------------------------------------------------------------------

print("\n🔍 Generating Full Robustness Tables (6x6) for All Scenarios...")

robustness_results = []

def calculate_objective_value(obj_name, assignment, c_it, work_hour_limit):
    v_person_vals = [sum(c_it[v, t] * (1 - assignment[v, t]) for t in time_slots) for v in volunteers]
    v_max_val = max(v_person_vals)
    v_min_val = min(v_person_vals)

    abs_diff = {
        (i, j): abs(v_person_vals[volunteers.index(i)] - v_person_vals[volunteers.index(j)])
        for i in volunteers for j in volunteers if i != j
    }

    if obj_name == "MinUsedIfNecessary":
        return sum(c_it[v, t] * assignment[v, t] for v in volunteers for t in time_slots)

    elif obj_name == "MinUsedIfNecessaryAndFairness":
        return sum(c_it[v, t] * assignment[v, t] for v in volunteers for t in time_slots) + lambda_weight * (v_max_val - v_min_val)

    elif obj_name == "MinUsedAndVarianceMissed":
        avg = np.mean(v_person_vals)
        fairness_term = sum((val - avg) ** 2 for val in v_person_vals)
        cost_term = sum(c_it[v, t] * assignment[v, t] for v in volunteers for t in time_slots)
        alpha = 0.6
        return alpha * fairness_term + (1 - alpha) * cost_term

    elif obj_name == "MinPairwiseGapAndCost":
        alpha = 0.6
        fairness_term = sum(abs_diff[i, j] for i in volunteers for j in volunteers if i != j)
        cost_term = sum(c_it[v, t] * assignment[v, t] for v in volunteers for t in time_slots)
        return alpha * fairness_term + (1 - alpha) * cost_term

    elif obj_name == "MaxMinIfNecessaryWithPenalty":
        beta = 0.7
        cost_term = sum(c_it[v, t] * assignment[v, t] for v in volunteers for t in time_slots)
        return beta * v_min_val - (1 - beta) * cost_term

    return None

import pandas as pd
import numpy as np

import pandas as pd
import numpy as np
from tabulate import tabulate  # Optional: for nice console tables

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def analyze_robustness_scores(robustness_df):
    scenarios = robustness_df["Scenario"].unique()
    all_tables = {}

    for scenario in scenarios:
        df_scenario = robustness_df[robustness_df["Scenario"] == scenario]

        pivot_df = df_scenario.pivot(index="FromModel", columns="EvaluatedBy", values="ObjValue")
        # Step 1: Invert maximization objective
        if 'MaxMinIfNecessaryWithPenalty' in pivot_df.columns:
            pivot_df['MaxMinIfNecessaryWithPenalty'] *= -1
        
        # Step 2: Apply Min-Max Normalization to each column
        pivot_norm = (pivot_df - pivot_df.min()) / (pivot_df.max() - pivot_df.min() + 1e-8)
        
        # Step 3: Compute Mean, Std, Robustness Score
        pivot_norm['Mean'] = pivot_norm.mean(axis=1)
        pivot_norm['Std'] = pivot_norm.std(axis=1)
        pivot_norm['RobustScore'] = 0.7 * pivot_norm['Mean'] + 0.3 * pivot_norm['Std']
        
        # Step 4: Sort by Robustness Score (lower is better)
        sorted_df = pivot_norm.sort_values('RobustScore', ascending=True)

        best_model = sorted_df.index[0]

        display_df = sorted_df[["Mean", "Std", "RobustScore"]].round(2)
        all_tables[scenario] = display_df

        # === 🎨 Plot as image === #
        fig, ax = plt.subplots(figsize=(10, len(display_df) * 0.6 + 1))
        ax.axis('off')

        cell_text = []
        for i, row in display_df.iterrows():
            row_vals = []
            for col in display_df.columns:
                val = f"{row[col]:.2f}"
                if i == best_model:
                    val = f"$\\bf{{{val}}}$"  # bold formatting in matplotlib with LaTeX
                row_vals.append(val)
            cell_text.append(row_vals)

        col_labels = list(display_df.columns)
        row_labels = list(display_df.index)

        table = ax.table(
            cellText=cell_text,
            rowLabels=row_labels,
            colLabels=col_labels,
            cellLoc='center',
            loc='center',
            colLoc='center'
        )
        table.auto_set_font_size(False)
        table.set_fontsize(12)
        table.scale(1.2, 1.2)

        plt.title(f"Robustness Table – Scenario: {scenario.upper()}", fontsize=14, pad=20)
        plt.tight_layout()
        plt.savefig(f"robustness_table_{scenario}.png", dpi=300)
        plt.show()

    return all_tables


# Loop through scenarios and build individual robustness tables
for scenario in data_model_scenarios:
    print(f"\n📘 Scenario: {scenario.upper()}")

    relevant_assignments = {k: v for k, v in all_assignments.items() if k.endswith(scenario)}
    models_in_scenario = list(relevant_assignments.keys())
    obj_names = [name.replace(f"_{scenario}", "") for name in models_in_scenario]

    # Gather values
    for source_model in models_in_scenario:
        assignment = relevant_assignments[source_model]
        from_model_name = source_model.replace(f"_{scenario}", "")

        scenario_data = scenario_data_map[scenario]
        scenario_c_it = scenario_data["c_it"]
        scenario_work_limit = scenario_data["work_hour_limit"]
        
        for target_obj in obj_names:
            value = calculate_objective_value(
                target_obj,
                assignment,
                scenario_c_it,
                scenario_work_limit
            )
            if value is not None:
                robustness_results.append({
                    "Scenario": scenario,
                    "FromModel": from_model_name,
                    "EvaluatedBy": target_obj,
                    "ObjValue": value
                })
        


    # Create and plot table for this scenario only
    df_scenario = pd.DataFrame([r for r in robustness_results if r["Scenario"] == scenario])
    if df_scenario.empty:
        print("⚠️ No robustness data for this scenario.")
        continue

    pivot_table = df_scenario.pivot_table(
        index='FromModel', columns='EvaluatedBy', values='ObjValue'
    )

    print("\n📊 Robustness Matrix:")
    print(pivot_table.round(2))

    # Visual table
    fig, ax = plt.subplots(figsize=(15, 6))
    ax.axis('off')

    the_table = ax.table(
        cellText=pivot_table.round(2).values,
        rowLabels=[f"From: {row}" for row in pivot_table.index],
        colLabels=[f"Eval: {col}" for col in pivot_table.columns],
        cellLoc='center',
        loc='center'
    )
    the_table.auto_set_font_size(False)
    the_table.set_fontsize(11)
    the_table.scale(1.2, 1.2)

    plt.title(f"🔁 Robustness Evaluation Table – Scenario: {scenario.upper()}",
              fontsize=14, pad=20)
    plt.tight_layout()
    plt.show()
    robust_df = pd.DataFrame(robustness_results)
    analyze_robustness_scores(robust_df)

    