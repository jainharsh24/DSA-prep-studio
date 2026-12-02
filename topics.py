"""
Topic and Subtopic taxonomy for LeetCode interview preparation.
Provides a hierarchical mapping of topics to relevant subtopics / patterns.
"""

TOPICS_MAP = {
    "Array": [
        "Two Pointers",
        "Sliding Window",
        "Prefix Sum",
        "Kadane's Algorithm",
        "Binary Search",
        "Sorting & Partitioning",
        "Matrix / 2D Array",
        "Intervals",
        "Simulation",
    ],
    "String": [
        "Two Pointers",
        "Sliding Window",
        "Palindromes",
        "Anagrams & Frequency",
        "String Matching / KMP",
        "Trie / Prefix Tree",
        "Parsing & Validation",
    ],
    "HashMap": [
        "Frequency Count",
        "Two Sum & Pair Matching",
        "Subarray Sum Equals K",
        "Group Anagrams / Bucketing",
        "Set Operations & Uniqueness",
        "Design with Hash Table",
    ],
    "Two Pointers": [
        "Opposite Direction (Left & Right)",
        "Same Direction (Fast & Slow)",
        "Running From Ends (Palindrome / Sorted)",
        "3Sum / 4Sum Multi-pointer",
        "Partitioning",
    ],
    "Sliding Window": [
        "Fixed Size Window",
        "Dynamic Size (Max / Min Window)",
        "Window with Frequency Map",
        "Shrinkable / Non-shrinkable Window",
    ],
    "Linked List": [
        "Fast & Slow Pointers (Floyd's Cycle)",
        "Reversal & In-place Modification",
        "Dummy Node Technique",
        "Merge & Sort Lists",
        "LRU / LFU Cache Design",
    ],
    "Stack & Queue": [
        "Monotonic Stack (Next Greater Element)",
        "Parentheses & Expression Evaluation",
        "Min Stack / Max Stack",
        "Monotonic Queue (Sliding Window Max)",
        "Queue with Stacks",
    ],
    "Tree": [
        "DFS (Pre-order, In-order, Post-order)",
        "BFS (Level Order Traversal)",
        "Binary Search Tree (BST) Properties",
        "Lowest Common Ancestor (LCA)",
        "Tree Construction & Serialization",
        "Diameter / Path Sum",
    ],
    "Heap / Priority Queue": [
        "Top K Frequent / Extreme Elements",
        "K-Way Merge",
        "Two Heaps (Find Median from Data Stream)",
        "Task Scheduler / Interval Scheduling",
    ],
    "Graph": [
        "BFS (Shortest Path in Unweighted Graph)",
        "DFS (Connected Components & Cycles)",
        "Topological Sort (Kahn's / DFS)",
        "Dijkstra's Algorithm (Shortest Path)",
        "Union-Find / Disjoint Set (DSU)",
        "Bipartite Graph & Graph Coloring",
    ],
    "Dynamic Programming": [
        "1D DP (Fibonacci / Climbing Stairs style)",
        "2D / Grid DP (Unique Paths, Min Path Sum)",
        "0/1 Knapsack & Subset Sum",
        "Unbounded Knapsack / Coin Change",
        "Longest Common Subsequence (LCS)",
        "Longest Increasing Subsequence (LIS)",
        "State Machine / Stock Buy & Sell",
        "Interval DP",
    ],
    "Backtracking": [
        "Subsets & Combinations",
        "Permutations",
        "Grid Search / Word Search",
        "N-Queens / Sudoku Solver",
        "Partitioning Problems",
    ],
    "Binary Search": [
        "Standard Target Search",
        "Rotated Sorted Array",
        "Binary Search on Answer / Range",
        "Median of Two Sorted Arrays",
    ],
    "Bit Manipulation": [
        "XOR Properties & Single Number",
        "Bitmasking & State Representation",
        "Counting Bits & Power of Two",
    ],
    "Greedy": [
        "Interval Scheduling / Overlap",
        "Jump Game / Reachability",
        "Gas Station / Circular Tour",
        "Two-City Scheduling",
    ],
    "Math & Number Theory": [
        "GCD / LCM (Euclidean Algorithm)",
        "Prime Numbers & Sieve of Eratosthenes",
        "Fast Exponentiation / Modular Arithmetic",
        "Geometry / Coordinate Geometry",
    ],
    "Trie": [
        "Prefix Search & Auto-complete",
        "Word Dictionary with Wildcards",
        "Bitwise Trie (Maximum XOR)",
    ],
}

LANGUAGES = [
    "Python",
    "Python3",
    "JavaScript",
    "TypeScript",
    "Java",
    "C++",
    "C",
    "Go",
    "Rust",
    "C#",
    "SQL",
]

DIFFICULTIES = ["Easy", "Medium", "Hard"]


def get_topics():
    """Return all topic names in alphabetical order."""
    return sorted(TOPICS_MAP.keys())


def get_subtopics(topic: str):
    """Return subtopics for a given topic."""
    return TOPICS_MAP.get(topic, ["General"])
