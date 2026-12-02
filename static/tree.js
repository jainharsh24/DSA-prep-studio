/**
 * LeetCode Interview Prep - D3.js Interactive Topic Tree
 * Features: Collapsible tree, node problem counts, side panel problem viewer,
 * greyed-out zero count nodes, search filter, and zoom/pan controls.
 */

let rawTreeData = null;
let rootNode = null;
let svg = null;
let gLink = null;
let gNode = null;
let treeLayout = null;
let zoomBehavior = null;
let selectedNodeId = null;
let showSolvedOnly = false;
let currentSearchTerm = "";

// Dimensions & Layout constants
const NODE_WIDTH = 240;
const NODE_HEIGHT = 42;
const DURATION = 350;

document.addEventListener("DOMContentLoaded", () => {
    initTopicTree();

    // Escape key closes side panel
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            closeSidePanel();
        }
    });
});

async function initTopicTree() {
    const loadingEl = document.getElementById("tree-loading");
    try {
        const response = await fetch("/api/tree");
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        rawTreeData = await response.json();

        if (loadingEl) loadingEl.style.display = "none";
        renderTree(rawTreeData);
    } catch (error) {
        console.error("Failed to load topic tree data:", error);
        if (loadingEl) {
            loadingEl.innerHTML = `
                <div class="tree-error-msg">
                    <span style="font-size: 2rem;">⚠️</span>
                    <p>Failed to load topic tree. Ensure database connection is active.</p>
                    <button class="btn btn-sm btn-secondary" onclick="location.reload()">Retry</button>
                </div>
            `;
        }
    }
}

function renderTree(data) {
    const container = document.getElementById("tree-canvas");
    if (!container) return;
    container.innerHTML = "";

    const width = container.clientWidth || 1000;
    const height = Math.max(container.clientHeight || 750, 750);

    // Setup SVG with Zoom & Pan
    svg = d3.select(container)
        .append("svg")
        .attr("width", "100%")
        .attr("height", height)
        .attr("viewBox", [0, 0, width, height])
        .attr("class", "tree-svg");

    // Defs for gradients & filters
    const defs = svg.append("defs");

    // Glow filter for active nodes
    const filter = defs.append("filter")
        .attr("id", "node-glow")
        .attr("x", "-50%")
        .attr("y", "-50%")
        .attr("width", "200%")
        .attr("height", "200%");
    filter.append("feGaussianBlur")
        .attr("stdDeviation", "3.5")
        .attr("result", "coloredBlur");
    const feMerge = filter.append("feMerge");
    feMerge.append("feMergeNode").attr("in", "coloredBlur");
    feMerge.append("feMergeNode").attr("in", "SourceGraphic");

    // Zoom container
    const g = svg.append("g").attr("class", "tree-root-group");

    zoomBehavior = d3.zoom()
        .scaleExtent([0.25, 2.5])
        .on("zoom", (event) => {
            g.attr("transform", event.transform);
        });

    svg.call(zoomBehavior);

    gLink = g.append("g").attr("class", "tree-links");
    gNode = g.append("g").attr("class", "tree-nodes");

    // Hierarchy and tree layout
    rootNode = d3.hierarchy(data, d => d.children);
    rootNode.x0 = height / 2;
    rootNode.y0 = 60;

    // By default, collapse subtopics of main topics, keeping root and main topics expanded
    if (rootNode.children) {
        rootNode.children.forEach(collapseSubtopics);
    }

    // Initial position
    const initialTransform = d3.zoomIdentity.translate(80, height / 2 - 40).scale(0.9);
    svg.call(zoomBehavior.transform, initialTransform);

    updateTree(rootNode);
}

// Collapse helper: collapse children into _children
function collapseSubtopics(d) {
    if (d.children) {
        d._children = d.children;
        d._children.forEach(collapseSubtopics);
        d.children = null;
    }
}

function expandNode(d) {
    if (d._children) {
        d.children = d._children;
        d._children = null;
    }
    if (d.children) {
        d.children.forEach(expandNode);
    }
}

function collapseNode(d) {
    if (d.children) {
        d._children = d.children;
        d._children.forEach(collapseNode);
        d.children = null;
    }
}

function updateTree(source) {
    // Determine dynamic height based on visible leaf count
    let visibleLeaves = 0;
    rootNode.each(d => {
        if (!d.children) visibleLeaves++;
    });

    const dynamicHeight = Math.max(700, visibleLeaves * 40);
    treeLayout = d3.tree().nodeSize([NODE_HEIGHT, NODE_WIDTH]);
    treeLayout(rootNode);

    const nodes = rootNode.descendants();
    const links = rootNode.links();

    // -------------------------------------------------------------------------
    // Nodes Update
    // -------------------------------------------------------------------------
    let i = 0;
    const node = gNode.selectAll("g.tree-node")
        .data(nodes, d => d.id || (d.id = ++i));

    // Enter new nodes at parent's previous position
    const nodeEnter = node.enter().append("g")
        .attr("class", d => getNodeClass(d))
        .attr("transform", () => `translate(${source.y0 || 0},${source.x0 || 0})`)
        .on("click", (event, d) => onNodeClick(event, d));

    // Outer clickable hit-box
    nodeEnter.append("rect")
        .attr("class", "node-hitbox")
        .attr("x", -12)
        .attr("y", -18)
        .attr("width", 210)
        .attr("height", 36)
        .attr("rx", 6)
        .attr("ry", 6);

    // Node Circle
    nodeEnter.append("circle")
        .attr("class", "node-circle")
        .attr("r", d => d.depth === 0 ? 9 : (d.depth === 1 ? 7.5 : 5.5));

    // Center dot / indicator for expandable nodes
    nodeEnter.append("circle")
        .attr("class", "node-inner-dot")
        .attr("r", d => d.depth === 0 ? 3.5 : 2.5);

    // Label Group
    const textGroup = nodeEnter.append("g")
        .attr("class", "node-text-group")
        .attr("transform", "translate(16, 4)");

    // Node Name Text
    textGroup.append("text")
        .attr("class", "node-label")
        .attr("dy", "0.1em")
        .text(d => d.data.name);

    // Count Pill (e.g. 4)
    const countBadge = textGroup.append("g")
        .attr("class", "node-count-badge")
        .attr("transform", function(d) {
            // Place after node name
            const labelLength = d.data.name.length * 7.5;
            return `translate(${labelLength + 8}, -8)`;
        });

    countBadge.append("rect")
        .attr("class", "count-badge-bg")
        .attr("rx", 9)
        .attr("ry", 9)
        .attr("width", d => Math.max(22, String(d.data.count).length * 8 + 14))
        .attr("height", 18);

    countBadge.append("text")
        .attr("class", "count-badge-text")
        .attr("x", d => Math.max(22, String(d.data.count).length * 8 + 14) / 2)
        .attr("y", 12.5)
        .attr("text-anchor", "middle")
        .text(d => d.data.count);

    // UPDATE existing nodes
    const nodeUpdate = node.merge(nodeEnter).transition().duration(DURATION)
        .attr("class", d => getNodeClass(d))
        .attr("transform", d => `translate(${d.y},${d.x})`);

    // Update styling on merge
    node.merge(nodeEnter).select(".node-circle")
        .attr("class", d => `node-circle ${d._children ? 'has-collapsed-children' : ''}`);

    // EXIT removing nodes
    node.exit().transition().duration(DURATION)
        .attr("transform", () => `translate(${source.y},${source.x})`)
        .remove();

    // -------------------------------------------------------------------------
    // Links Update
    // -------------------------------------------------------------------------
    const link = gLink.selectAll("path.tree-link")
        .data(links, d => d.target.id);

    // Enter new links
    const linkEnter = link.enter().append("path")
        .attr("class", d => `tree-link ${d.target.data.count > 0 ? 'link-active' : 'link-zero'}`)
        .attr("d", () => {
            const o = { x: source.x0 || 0, y: source.y0 || 0 };
            return diagonal({ source: o, target: o });
        });

    // Merge and transition links
    link.merge(linkEnter).transition().duration(DURATION)
        .attr("class", d => `tree-link ${d.target.data.count > 0 ? 'link-active' : 'link-zero'}`)
        .attr("d", diagonal);

    // Exit links
    link.exit().transition().duration(DURATION)
        .attr("d", () => {
            const o = { x: source.x, y: source.y };
            return diagonal({ source: o, target: o });
        })
        .remove();

    // Stash old positions for smooth transitions
    nodes.forEach(d => {
        d.x0 = d.x;
        d.y0 = d.y;
    });
}

// Bezier curve diagonal generator
function diagonal(d) {
    return d3.linkHorizontal()
        .x(p => p.y)
        .y(p => p.x)(d);
}

// Determine node CSS class based on counts and selection
function getNodeClass(d) {
    const isZero = d.data.count === 0;
    const isSelected = selectedNodeId === d.id;
    const isMatch = currentSearchTerm && d.data.name.toLowerCase().includes(currentSearchTerm.toLowerCase());

    let classes = ["tree-node"];
    classes.push(isZero ? "node-zero" : "node-has-problems");
    if (isSelected) classes.push("node-selected");
    if (isMatch) classes.push("node-highlighted");
    if (d._children) classes.push("node-collapsed");
    return classes.join(" ");
}

// Node click handler: Toggles expansion AND opens side panel
function onNodeClick(event, d) {
    event.stopPropagation();
    selectedNodeId = d.id;

    // Toggle children if present
    if (d.children) {
        d._children = d.children;
        d.children = null;
    } else if (d._children) {
        d.children = d._children;
        d._children = null;
    }

    updateTree(d);

    // Open side panel with problems under this node
    openSidePanel(d.data);
}

// -----------------------------------------------------------------------------
// Side Panel Logic
// -----------------------------------------------------------------------------
function openSidePanel(nodeData) {
    const panel = document.getElementById("side-panel");
    const backdrop = document.getElementById("side-panel-backdrop");
    const titleEl = document.getElementById("panel-node-title");
    const typeEl = document.getElementById("panel-node-type");
    const countBadgeEl = document.getElementById("panel-problem-count-badge");
    const subtitleEl = document.getElementById("panel-parent-info");
    const listContainer = document.getElementById("panel-problems-list");
    const emptyState = document.getElementById("panel-empty-state");
    const emptyNodeName = document.getElementById("empty-node-name");
    const addBtn = document.getElementById("panel-add-problem-btn");

    if (!panel) return;

    // Populate Headers
    titleEl.textContent = nodeData.name;
    const isRoot = nodeData.type === "root";
    const isSub = nodeData.type === "subtopic";

    if (isRoot) {
        typeEl.textContent = "All DSA Problems";
        typeEl.className = "badge badge-topic";
        subtitleEl.textContent = "Master view across all topics and subtopics";
    } else if (isSub) {
        typeEl.textContent = "Subtopic Pattern";
        typeEl.className = "badge badge-subtopic";
        subtitleEl.textContent = `Under Topic: ${nodeData.topic || 'General'}`;
    } else {
        typeEl.textContent = "Main Topic";
        typeEl.className = "badge badge-topic";
        subtitleEl.textContent = `${nodeData.children ? nodeData.children.length : 0} Patterns under this topic`;
    }

    const count = nodeData.count || 0;
    countBadgeEl.textContent = `${count} Solved`;
    countBadgeEl.className = count > 0 ? "badge badge-diff-easy" : "badge badge-count";

    // Setup Add Problem button link with pre-filled topic/subtopic
    if (addBtn) {
        let addUrl = "/problems#add-form";
        if (nodeData.type === "topic") {
            addUrl = `/problems?topic=${encodeURIComponent(nodeData.name)}#add-form`;
        } else if (nodeData.type === "subtopic") {
            addUrl = `/problems?topic=${encodeURIComponent(nodeData.topic || '')}&subtopic=${encodeURIComponent(nodeData.name)}#add-form`;
        }
        addBtn.href = addUrl;
    }

    // Populate Problems List
    const problems = nodeData.problems || [];
    listContainer.innerHTML = "";

    if (problems.length > 0) {
        if (emptyState) emptyState.style.display = "none";
        listContainer.style.display = "flex";

        problems.forEach(p => {
            const card = document.createElement("a");
            card.href = `/problems/${p.id}`;
            card.className = "panel-problem-card";

            const diffClass = `badge-diff-${(p.difficulty || 'medium').toLowerCase()}`;

            card.innerHTML = `
                <div class="panel-card-header">
                    <span class="panel-problem-no font-mono">#${p.leetcode_no}</span>
                    <span class="badge ${diffClass}">${p.difficulty}</span>
                </div>
                <div class="panel-problem-title">${escapeHtml(p.title)}</div>
                <div class="panel-problem-footer">
                    <span class="panel-card-pattern">${escapeHtml(p.subtopic || p.topic || '')}</span>
                    <span class="panel-card-arrow">View Code ↗</span>
                </div>
            `;
            listContainer.appendChild(card);
        });
    } else {
        listContainer.style.display = "none";
        if (emptyState) {
            emptyState.style.display = "block";
            if (emptyNodeName) emptyNodeName.textContent = nodeData.name;
        }
    }

    // Open Drawer
    panel.classList.add("active");
    if (backdrop) backdrop.classList.add("active");
    panel.setAttribute("aria-hidden", "false");
}

function closeSidePanel() {
    const panel = document.getElementById("side-panel");
    const backdrop = document.getElementById("side-panel-backdrop");

    if (panel) {
        panel.classList.remove("active");
        panel.setAttribute("aria-hidden", "true");
    }
    if (backdrop) backdrop.classList.remove("active");
}

// -----------------------------------------------------------------------------
// Toolbar Controls: Expand, Collapse, Solved Toggle, Reset Zoom, Search
// -----------------------------------------------------------------------------
function expandAllNodes() {
    if (!rootNode) return;
    expandNode(rootNode);
    updateTree(rootNode);
}

function collapseAllNodes() {
    if (!rootNode) return;
    if (rootNode.children) {
        rootNode.children.forEach(collapseSubtopics);
    }
    updateTree(rootNode);
}

function resetTreeView() {
    if (!svg || !zoomBehavior || !rootNode) return;
    const container = document.getElementById("tree-canvas");
    const height = Math.max(container.clientHeight || 750, 750);
    const initialTransform = d3.zoomIdentity.translate(80, height / 2 - 40).scale(0.9);

    svg.transition().duration(500).call(zoomBehavior.transform, initialTransform);
}

function toggleSolvedOnly() {
    showSolvedOnly = !showSolvedOnly;
    const btn = document.getElementById("toggle-solved-btn");
    const icon = document.getElementById("solved-toggle-icon");
    const text = document.getElementById("solved-toggle-text");

    if (btn) {
        if (showSolvedOnly) {
            btn.classList.add("btn-primary");
            btn.classList.remove("btn-secondary");
            if (icon) icon.textContent = "✓";
            if (text) text.textContent = "Showing Solved Only";
        } else {
            btn.classList.remove("btn-primary");
            btn.classList.add("btn-secondary");
            if (icon) icon.textContent = "👁️";
            if (text) text.textContent = "Show Solved Only";
        }
    }

    // Re-filter the tree data or toggle visibility
    if (showSolvedOnly) {
        filterSolvedOnly(rootNode);
    } else {
        // Restore full tree from rawTreeData
        renderTree(rawTreeData);
    }
}

function filterSolvedOnly(node) {
    if (!node) return;
    if (node.children) {
        node.children = node.children.filter(c => c.data.count > 0);
        node.children.forEach(filterSolvedOnly);
    }
    if (node._children) {
        node._children = node._children.filter(c => c.data.count > 0);
        node._children.forEach(filterSolvedOnly);
    }
    updateTree(node);
}

// Search Filter
function filterTreeNodes(term) {
    currentSearchTerm = term.trim().toLowerCase();
    const clearBtn = document.getElementById("clear-search-btn");
    if (clearBtn) {
        clearBtn.style.display = currentSearchTerm ? "block" : "none";
    }

    if (!rootNode) return;

    if (!currentSearchTerm) {
        updateTree(rootNode);
        return;
    }

    // Auto-expand nodes that match or have matching descendants
    rootNode.each(d => {
        const matches = d.data.name.toLowerCase().includes(currentSearchTerm);
        if (matches) {
            let curr = d.parent;
            while (curr) {
                if (curr._children) {
                    curr.children = curr._children;
                    curr._children = null;
                }
                curr = curr.parent;
            }
        }
    });

    updateTree(rootNode);
}

function clearTreeSearch() {
    const input = document.getElementById("tree-search-input");
    if (input) input.value = "";
    filterTreeNodes("");
}

function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
