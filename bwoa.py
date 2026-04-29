
import numpy as np
from numpy import pi, cos, sin, sqrt, exp, arccos
from numpy.linalg import norm
from config import *

def s_transfer(x):
    """Improved S-shaped transfer function for binary conversion (Eq. 24)."""
    return 1.0 / (1.0 + np.exp(-10.0 * (x - 0.5)))

def continuous_to_binary(X):
    """Convert continuous whale position to binary vector (Eq. 24)."""
    probs = s_transfer(X)
    rand_vals = np.random.random(len(X))
    return (rand_vals < probs).astype(int)

class BWOA_Scheduler:
    """Binary Whale Optimization Algorithm for single-satellite task scheduling."""

    def __init__(self, meta_tasks, initial_battery=1.0):
        self.meta_tasks = sorted(meta_tasks, key=lambda mt: mt.t_start)
        self.n_tasks = len(self.meta_tasks)
        self.initial_battery = initial_battery
        self.t_starts = np.array([mt.t_start for mt in self.meta_tasks])
        self.t_ends = np.array([mt.t_end for mt in self.meta_tasks])
        self.durations = np.array([mt.duration for mt in self.meta_tasks])

    def evaluate(self, binary_vector):
        selected_idx = np.where(binary_vector == 1)[0]
        if len(selected_idx) == 0:
            return 0
        executed = 0
        battery = self.initial_battery
        last_end = -float("inf")
        for idx in selected_idx:
            if self.durations[idx] < D_MIN:
                continue
            if battery < E_MIN:
                continue
            if last_end > -float("inf") and last_end + T_DATA_PROCESS > self.t_starts[idx]:
                continue
            battery -= E_PER_TASK
            last_end = self.t_ends[idx]
            executed += 1
        return executed

    def optimize(self, population_size=None, max_iter=None):
        pop_size = population_size or BWOA_POPULATION
        n_iter = max_iter or BWOA_ITERATIONS
        dim = self.n_tasks
        if dim == 0:
            return np.array([], dtype=int), 0, [0]

        population = np.random.random((pop_size, dim))
        fitness = np.zeros(pop_size, dtype=int)
        best_solution = np.zeros(dim, dtype=int)
        best_fitness = 0
        invalid_mask = self.durations < D_MIN

        for i in range(pop_size):
            binary = continuous_to_binary(population[i])
            if invalid_mask.any():
                binary = binary & (~invalid_mask)
            fitness[i] = self.evaluate(binary)
            if fitness[i] > best_fitness:
                best_fitness = fitness[i]
                best_solution = binary.copy()

        best_position = population[np.argmax(fitness)].copy()
        fitness_history = [best_fitness]

        for g in range(n_iter):
            a = 2.0 - 2.0 * g / max(1, n_iter)
            for i in range(pop_size):
                r1, r2 = np.random.random(dim), np.random.random(dim)
                A = 2.0 * a * r1 - a
                C = 2.0 * r2
                p = np.random.random()
                l = 2.0 * np.random.random(dim) - 1.0

                if p < BWOA_PI:
                    abs_A = np.abs(A)
                    if np.any(abs_A < 1.0):
                        D = np.abs(C * best_position - population[i])
                        population[i] = best_position - A * D
                    else:
                        rand_idx = np.random.randint(pop_size)
                        D = np.abs(C * population[rand_idx] - population[i])
                        population[i] = population[rand_idx] - A * D
                else:
                    D = np.abs(best_position - population[i])
                    population[i] = best_position + D * np.exp(BWOA_B * l) * np.cos(2.0 * pi * l)

                population[i] = np.clip(population[i], 0.0, 1.0)
                binary = continuous_to_binary(population[i])
                if invalid_mask.any():
                    binary = binary & (~invalid_mask)
                fit = self.evaluate(binary)
                if fit > fitness[i]:
                    fitness[i] = fit
                if fit > best_fitness:
                    best_fitness = fit
                    best_solution = binary.copy()
                    best_position = population[i].copy()

            fitness_history.append(best_fitness)

        return best_solution, best_fitness, fitness_history

def bwoa_single_satellite_scheduling(meta_tasks, initial_battery=1.0):
    if len(meta_tasks) == 0:
        return [], 0, []
    scheduler = BWOA_Scheduler(meta_tasks, initial_battery)
    best_sol, best_fit, history = scheduler.optimize()
    executed_indices = np.where(best_sol == 1)[0]
    executed_tasks = [meta_tasks[i] for i in executed_indices]
    return executed_tasks, best_fit, history
