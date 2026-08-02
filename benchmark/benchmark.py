#!/usr/bin/env python3
"""
Sudoku Solver Benchmarking Script (9x9 and 16x16 Support)
Generates Sudoku puzzles across five difficulty levels for both 9x9 and 16x16 sizes,
and evaluates performance across three solving algorithms:
1. DLX (Dancing Links / Exact Cover)
2. Heuristic Solver with Constraint Propagation
3. Naive Recursive Backtracking

Saves individual puzzle runs and summarized difficulty averages (separately for each size)
into an Excel spreadsheet.
"""

import sys
import os
import time
import copy
import argparse
import math
from typing import List, Dict, Any, Tuple
import pandas as pd

# Add sudokuSolver subdirectory to python path so we can import modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), 'sudokuSolver')))

try:
    from Sudoku.puzzleGenerator2 import generate_sudoku
    from Sudoku.heuristicSolver2 import solve_with_performance_tracking
    from Sudoku.recursiveBacktracking import solve_backtracking
    from Sudoku.integration import solve_sudoku as solve_dlx
except ImportError as e:
    print(f"Error importing Sudoku solver modules: {e}")
    print("Please make sure you run this script from the root of the sudoku-solver repository.")
    sys.exit(1)


# Define clue count tables for each size and difficulty level
CLUE_TABLES = {
    9: {
        'Beginner': 50,
        'Easy': 40,
        'Medium': 35,
        'Hard': 27,
        'Extreme': 20
    },
    16: {
        'Beginner': 160,
        'Easy': 125,
        'Medium': 110,
        'Hard': 85,
        'Extreme': 65
    }
}


def board_to_string(board: List[List[int]]) -> str:
    """Convert a board of any size (9x9 or 16x16) into a comma-separated string."""
    return ",".join(str(cell) for row in board for cell in row)


def is_solution_valid(board: List[List[int]], original_board: List[List[int]] = None) -> bool:
    """
    Validates if a solved Sudoku board complies with all Sudoku rules and matches original clues.
    Supports both 9x9 and 16x16 grid sizes dynamically.
    """
    if not board:
        return False
    n = len(board)
    if any(len(row) != n for row in board):
        return False
        
    # Check that box size is a perfect square
    bs = math.isqrt(n)
    if bs * bs != n:
        return False
        
    # Check that original board clues are preserved
    if original_board:
        for r in range(n):
            for c in range(n):
                if original_board[r][c] != 0 and board[r][c] != original_board[r][c]:
                    return False

    # Check rows and columns
    valid_set = list(range(1, n + 1))
    for i in range(n):
        # Check Row
        if sorted(board[i]) != valid_set:
            return False
        # Check Column
        col = [board[r][i] for r in range(n)]
        if sorted(col) != valid_set:
            return False

    # Check sub-boxes
    for r_start in range(0, n, bs):
        for c_start in range(0, n, bs):
            box = [board[r][c] for r in range(r_start, r_start + bs) for c in range(c_start, c_start + bs)]
            if sorted(box) != valid_set:
                return False

    return True


def run_benchmark(sizes: List[int], puzzles_per_level: int, backtrack_timeout: float) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Generates and benchmarks puzzles across specified sizes and difficulty levels.
    Returns detailed run logs and calculated summary statistics.
    """
    run_records = []
    
    total_puzzles = len(sizes) * len(CLUE_TABLES[9]) * puzzles_per_level
    current_puzzle_num = 0
    
    print("=" * 80)
    print(f"Starting Sudoku Solver Benchmark")
    print(f"Grid Sizes to evaluate: {sizes}")
    print(f"Puzzles per difficulty level: {puzzles_per_level}")
    print(f"Total puzzles to test: {total_puzzles}")
    print(f"Recursive Backtracking Timeout: {backtrack_timeout} seconds")
    print("=" * 80)
    
    for size in sizes:
        print(f"\n==================== GRID SIZE {size}x{size} ====================")
        clue_table = CLUE_TABLES[size]
        
        for difficulty_name, clue_count in clue_table.items():
            print(f"\n---> Generating & testing {puzzles_per_level} puzzles for level: {difficulty_name} ({clue_count} clues)")
            
            for p_idx in range(1, puzzles_per_level + 1):
                current_puzzle_num += 1
                print(f"  [{current_puzzle_num}/{total_puzzles}] {size}x{size} {difficulty_name} puzzle #{p_idx}... ", end="", flush=True)
                
                # Generate puzzle
                puzzle_board, _ = generate_sudoku(clue_count, n=size)
                puzzle_str = board_to_string(puzzle_board)
                
                # ----------------- 1. DLX SOLVER -----------------
                board_dlx = copy.deepcopy(puzzle_board)
                start_time = time.perf_counter()
                try:
                    dlx_solution = solve_dlx(board_dlx, n=size)
                    dlx_time_ms = (time.perf_counter() - start_time) * 1000
                    dlx_solved = dlx_solution is not None and is_solution_valid(dlx_solution, puzzle_board)
                except Exception as e:
                    dlx_time_ms = (time.perf_counter() - start_time) * 1000
                    dlx_solved = False
                    
                # --------------- 2. HEURISTIC SOLVER ---------------
                board_heur = copy.deepcopy(puzzle_board)
                start_time = time.perf_counter()
                try:
                    heur_res = solve_with_performance_tracking(board_heur, n=size)
                    heur_time_ms = (time.perf_counter() - start_time) * 1000
                    
                    # Check if solve succeeded
                    heur_solved = heur_res.get('solved', False)
                    heur_sol_board = heur_res.get('solution', board_heur)
                    heur_solved = heur_solved and is_solution_valid(heur_sol_board, puzzle_board)
                except Exception as e:
                    heur_time_ms = (time.perf_counter() - start_time) * 1000
                    heur_solved = False
                    
                # ------------- 3. BACKTRACKING SOLVER -------------
                board_bt = copy.deepcopy(puzzle_board)
                start_time = time.perf_counter()
                try:
                    # We bound recursive backtracking with a timeout parameter
                    bt_solved = solve_backtracking(board_bt, time_limit=backtrack_timeout, n=size)
                    bt_time_ms = (time.perf_counter() - start_time) * 1000
                    bt_solved = bt_solved and is_solution_valid(board_bt, puzzle_board)
                except Exception as e:
                    bt_time_ms = (time.perf_counter() - start_time) * 1000
                    bt_solved = False
                    
                # Record run results
                record = {
                    'Puzzle ID': current_puzzle_num,
                    'Grid Size': f"{size}x{size}",
                    'Difficulty': difficulty_name,
                    'Clues': clue_count,
                    'Puzzle Board String': puzzle_str,
                    'DLX Time (ms)': round(dlx_time_ms, 4),
                    'DLX Solved': dlx_solved,
                    'Heuristic Time (ms)': round(heur_time_ms, 4),
                    'Heuristic Solved': heur_solved,
                    'Backtracking Time (ms)': round(bt_time_ms, 4),
                    'Backtracking Solved': bt_solved
                }
                run_records.append(record)
                
                # Print quick progress status
                bt_status = f"{round(bt_time_ms, 1)}ms" if bt_solved else f"Timeout (>={round(bt_time_ms, 1)}ms)"
                print(f"DLX: {round(dlx_time_ms, 2)}ms | Heur: {round(heur_time_ms, 2)}ms | Backtrack: {bt_status}")

    # Compute Averages
    df_runs = pd.DataFrame(run_records)
    avg_records = []
    
    for size in sizes:
        clue_table = CLUE_TABLES[size]
        df_size = df_runs[df_runs['Grid Size'] == f"{size}x{size}"]
        
        for difficulty_name in clue_table.keys():
            df_diff = df_size[df_size['Difficulty'] == difficulty_name]
            clue_count = clue_table[difficulty_name]
            
            # DLX Solved Averages
            dlx_all = df_diff['DLX Time (ms)'].mean()
            dlx_success_only = df_diff[df_diff['DLX Solved'] == True]['DLX Time (ms)'].mean()
            dlx_success_rate = (df_diff['DLX Solved'].sum() / len(df_diff)) * 100
            
            # Heuristic Solved Averages
            heur_all = df_diff['Heuristic Time (ms)'].mean()
            heur_success_only = df_diff[df_diff['Heuristic Solved'] == True]['Heuristic Time (ms)'].mean()
            heur_success_rate = (df_diff['Heuristic Solved'].sum() / len(df_diff)) * 100
            
            # Backtracking Solved Averages
            bt_all = df_diff['Backtracking Time (ms)'].mean()
            bt_success_only = df_diff[df_diff['Backtracking Solved'] == True]['Backtracking Time (ms)'].mean() if df_diff['Backtracking Solved'].sum() > 0 else float('nan')
            bt_success_rate = (df_diff['Backtracking Solved'].sum() / len(df_diff)) * 100
            
            avg_records.append({
                'Grid Size': f"{size}x{size}",
                'Difficulty': difficulty_name,
                'Clues': clue_count,
                'DLX Success Rate (%)': round(dlx_success_rate, 1),
                'DLX Avg Time - All (ms)': round(dlx_all, 3),
                'DLX Avg Time - Solved Only (ms)': round(dlx_success_only, 3) if not pd.isna(dlx_success_only) else "N/A",
                
                'Heuristic Success Rate (%)': round(heur_success_rate, 1),
                'Heuristic Avg Time - All (ms)': round(heur_all, 3),
                'Heuristic Avg Time - Solved Only (ms)': round(heur_success_only, 3) if not pd.isna(heur_success_only) else "N/A",
                
                'Backtracking Success Rate (%)': round(bt_success_rate, 1),
                'Backtracking Avg Time - All (ms)': round(bt_all, 3),
                'Backtracking Avg Time - Solved Only (ms)': round(bt_success_only, 3) if not pd.isna(bt_success_only) else "N/A"
            })
        
    return run_records, avg_records


def main():
    parser = argparse.ArgumentParser(description="Sudoku Solvers Performance Benchmark (9x9 and 16x16)")
    parser.add_argument(
        '--puzzles-per-level', 
        type=int, 
        default=20, 
        help='Number of puzzles to generate and test per difficulty level (default: 20)'
    )
    parser.add_argument(
        '--backtrack-timeout', 
        type=float, 
        default=1.0, 
        help='Timeout limit in seconds for recursive backtracking to keep benchmark time reasonable (default: 1.0)'
    )
    parser.add_argument(
        '--output', 
        type=str, 
        default='sudoku_benchmark_results.xlsx', 
        help='Excel output file name (default: sudoku_benchmark_results.xlsx)'
    )
    parser.add_argument(
        '--sizes',
        type=int,
        nargs='+',
        default=[9, 16],
        help='Grid sizes to benchmark (default: 9 16)'
    )
    args = parser.parse_args()
    
    # Run Benchmark
    run_records, avg_records = run_benchmark(args.sizes, args.puzzles_per_level, args.backtrack_timeout)
    
    # Create DataFrames
    df_runs = pd.DataFrame(run_records)
    df_avg = pd.DataFrame(avg_records)
    
    # Save to Excel
    print(f"\nSaving results to {args.output}...")
    try:
        with pd.ExcelWriter(args.output, engine='openpyxl') as writer:
            df_runs.to_excel(writer, sheet_name='Puzzle Runs', index=False)
            df_avg.to_excel(writer, sheet_name='Difficulty Averages', index=False)
        print(f"SUCCESS: Benchmark results saved to '{args.output}'!")
    except Exception as e:
        print(f"ERROR: Failed to write to Excel file: {e}")
        print("Falling back to saving as CSV files...")
        df_runs.to_csv('sudoku_benchmark_runs.csv', index=False)
        df_avg.to_csv('sudoku_benchmark_averages.csv', index=False)
        print("Saved 'sudoku_benchmark_runs.csv' and 'sudoku_benchmark_averages.csv'.")
        
    # Print Beautiful Summary
    for size in args.sizes:
        print("\n" + "=" * 90)
        print(f"                      SUMMARY BENCHMARK RESULTS FOR {size}x{size}")
        print("=" * 90)
        print(f"{'Difficulty':<11} | {'DLX Avg':<11} {'DLX S%':<6} | {'Heuristic Avg':<13} {'Heur S%':<7} | {'Backtrack Avg':<13} {'BT S%':<6}")
        print("-" * 90)
        size_str = f"{size}x{size}"
        size_avgs = [avg for avg in avg_records if avg['Grid Size'] == size_str]
        for avg in size_avgs:
            bt_avg_str = f"{avg['Backtracking Avg Time - All (ms)']:.2f}" if not pd.isna(avg['Backtracking Avg Time - All (ms)']) else "N/A"
            print(f"{avg['Difficulty']:<11} | "
                  f"{avg['DLX Avg Time - All (ms)']:>8.2f} ms {avg['DLX Success Rate (%)']:>5.1f}% | "
                  f"{avg['Heuristic Avg Time - All (ms)']:>10.2f} ms {avg['Heuristic Success Rate (%)']:>6.1f}% | "
                  f"{bt_avg_str:>10} ms {avg['Backtracking Success Rate (%)']:>5.1f}%")
        print("=" * 90)
    print("\nAll measurements in milliseconds (ms). Avg columns include timeouts where applicable.")
    print("S% refers to the success rate of the solver completing within the designated time limit.")
    print("=" * 90 + "\n")


if __name__ == "__main__":
    main()
