import ApiService, { API_CONFIG } from "../services/enhancedApiService.js";

const state = {
  contents: [],
  filtered: [],
  analytics: null,
  upcoming: [],
  view: "grid",
  page: 1,
  pageSize: 9,
  sort: "newest",
  query: "",
  filters: { class_name: "", content_type: "", priority: "", status: "" },
  editingId: null,
  selectedId: null,
  selectedIds: new Set(),
};

const $ = (id) => document.getElementById(id);
const elements = {
  grid: $("contentGrid"),
  tableWrap: $("tableWrap"),
  table: $("contentTable"),
  search: $("searchInput"),
  classFilter: $("classFilter"),
  typeFilter: $("typeFilter"),
  priorityFilter: $("priorityFilter"),
  statusFilter: $("statusFilter"),
  pagination: $("paginationButtons"),
  toastRegion: $("toastRegion"),
};

document.addEventListener("DOMContentLoaded", init);

function init() {
  const hour = new Date().getHours();
  $("dayPeriod").textContent = hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening";
  bindEvents();
  restorePreferences();
  loadData();
}

function bindEvents() {
  $("addContentBtn").addEventListener("click", () => openContentModal());
  $("sidebarAddBtn").addEventListener("click", () => openContentModal());
  $("sidebarImportBtn").addEventListener("click", () => openModal("bulkModal"));
  $("exportBtn").addEventListener("click", exportCsv);
  $("refreshBtn").addEventListener("click", loadData);
  $("menuBtn").addEventListener("click", toggleSidebar);
  $("sidebarOverlay").addEventListener("click", toggleSidebar);
  $("filterToggle").addEventListener("click", () => $("filterRow").classList.toggle("open"));
  $("clearFilters").addEventListener("click", clearFilters);
  $("sortSelect").addEventListener("change", (event) => {
    state.sort = event.target.value;
    persistPreferences();
    applyFilters();
  });
  $("pageSizeSelect").addEventListener("change", (event) => {
    state.pageSize = Number(event.target.value);
    persistPreferences();
    applyFilters();
  });
  $("gridViewBtn").addEventListener("click", () => setView("grid"));
  $("tableViewBtn").addEventListener("click", () => setView("table"));
  $("chartPeriod").addEventListener("change", renderAnalytics);
  $("viewAllDeadlines").addEventListener("click", () => {
    state.filters = { class_name: "", content_type: "", priority: "", status: "" };
    elements.search.value = "";
    state.query = "";
    applyFilters();
    document.querySelector("#content").scrollIntoView({ behavior: "smooth" });
  });

  let searchTimer;
  elements.search.addEventListener("input", (event) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.query = event.target.value.trim().toLowerCase();
      applyFilters();
    }, 180);
  });

  [elements.classFilter, elements.typeFilter, elements.priorityFilter, elements.statusFilter].forEach((select) => {
    select.addEventListener("change", () => {
      state.filters.class_name = elements.classFilter.value;
      state.filters.content_type = elements.typeFilter.value;
      state.filters.priority = elements.priorityFilter.value;
      state.filters.status = elements.statusFilter.value;
      applyFilters();
    });
  });

  elements.grid.addEventListener("click", handleRecordAction);
  elements.table.addEventListener("click", handleRecordAction);
  elements.grid.addEventListener("change", handleSelectionChange);
  elements.table.addEventListener("change", handleSelectionChange);
  $("selectAllCheckbox").addEventListener("change", toggleSelectAll);
  $("clearSelectionBtn").addEventListener("click", clearSelection);
  $("bulkDeleteBtn").addEventListener("click", openBulkDelete);
  $("closeDrawerBtn").addEventListener("click", closeDetailDrawer);
  $("drawerOverlay").addEventListener("click", closeDetailDrawer);
  elements.pagination.addEventListener("click", handlePagination);

  $("contentForm").addEventListener("submit", saveContent);
  $("submitBulkBtn").addEventListener("click", importBulk);
  $("sendNotifyBtn").addEventListener("click", sendNotification);
  $("confirmDeleteBtn").addEventListener("click", deleteRecord);

  document.querySelectorAll("[data-close]").forEach((button) => {
    button.addEventListener("click", () => closeModal(button.dataset.close));
  });
  document.querySelectorAll(".modal").forEach((modal) => {
    modal.addEventListener("click", (event) => {
      if (event.target === modal) closeModal(modal.id);
    });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "/" && document.activeElement.tagName !== "INPUT" && document.activeElement.tagName !== "TEXTAREA") {
      event.preventDefault();
      elements.search.focus();
    }
    if (event.key === "Escape") {
      document.querySelectorAll(".modal:not([hidden])").forEach((modal) => closeModal(modal.id));
      $("sidebar").classList.remove("open");
      $("sidebarOverlay").classList.remove("visible");
      closeDetailDrawer();
    }
  });

  document.querySelectorAll(".nav-link[href^='#']").forEach((link) => {
    link.addEventListener("click", () => {
      document.querySelectorAll(".nav-link").forEach((item) => item.classList.remove("active"));
      link.classList.add("active");
    });
  });
}

async function loadData() {
  const refreshIcon = $("refreshBtn").querySelector("i");
  refreshIcon.classList.add("fa-spin");
  setDatabaseStatus("checking", "Synchronizing...");

  try {
    const [contents, analytics, upcoming] = await Promise.all([
      ApiService.get("/schools/", { limit: 1000 }),
      ApiService.get("/schools/analytics/dashboard").catch(() => null),
      ApiService.get("/schools/scheduled/upcoming", { days: 30 }).catch(() => ({ upcoming: [] })),
    ]);

    state.contents = Array.isArray(contents) ? contents : contents.data || [];
    state.analytics = analytics;
    state.upcoming = Array.isArray(upcoming)
      ? upcoming
      : upcoming.scheduled_content || upcoming.upcoming || upcoming.contents || [];
    populateFilters();
    applyFilters();
    renderMetrics();
    renderAnalytics();
    renderInsights();
    renderDeadlines();
    setDatabaseStatus("online", `${state.contents.length} records synchronized`);
  } catch (error) {
    console.error(error);
    setDatabaseStatus("offline", "Database unavailable");
    elements.grid.innerHTML = errorState("Unable to load school records", "Check that the backend is running and refresh the page.");
    showToast("Could not connect to the database.", "error");
  } finally {
    refreshIcon.classList.remove("fa-spin");
  }
}

function setDatabaseStatus(status, message) {
  const label = $("databaseStatus");
  const progress = $("databaseProgress");
  label.textContent = status === "online" ? "Connected" : status === "offline" ? "Offline" : "Checking";
  label.className = status;
  progress.style.width = status === "online" ? "100%" : status === "offline" ? "18%" : "58%";
  $("databaseMessage").textContent = message;
}

function populateFilters() {
  const classes = [...new Set(state.contents.map((item) => item.class_name).filter(Boolean))].sort();
  const types = [...new Set(state.contents.map((item) => item.content_type).filter(Boolean))].sort();
  fillSelect(elements.classFilter, classes, "All classes");
  fillSelect(elements.typeFilter, types, "All types");
}

function fillSelect(select, values, placeholder) {
  const current = select.value;
  select.innerHTML = `<option value="">${placeholder}</option>` + values.map((value) => `<option value="${escapeHtml(value)}">${titleCase(value)}</option>`).join("");
  if (values.includes(current)) select.value = current;
}

function applyFilters() {
  const query = state.query;
  state.filtered = state.contents.filter((item) => {
    const haystack = [item.title, item.description, item.subject, item.teacher_id, item.class_name, item.tags?.join(" ")].filter(Boolean).join(" ").toLowerCase();
    return (!query || haystack.includes(query))
      && (!state.filters.class_name || item.class_name === state.filters.class_name)
      && (!state.filters.content_type || item.content_type === state.filters.content_type)
      && (!state.filters.priority || (item.priority || "medium") === state.filters.priority)
      && (!state.filters.status || (item.status || "published") === state.filters.status);
  });
  state.filtered.sort(getSortComparator());
  state.page = 1;
  renderRecords();
  updateFilterCount();
}

function getSortComparator() {
  const compareText = (a, b) => String(a || "").localeCompare(String(b || ""));
  const compareDate = (a, b) => String(a || "0000-00-00").localeCompare(String(b || "0000-00-00"));
  return {
    newest: (a, b) => compareDate(b.date_uploaded, a.date_uploaded),
    oldest: (a, b) => compareDate(a.date_uploaded, b.date_uploaded),
    title: (a, b) => compareText(a.title, b.title),
    views: (a, b) => (Number(b.views) || 0) - (Number(a.views) || 0),
    due_date: (a, b) => compareDate(a.due_date, b.due_date),
  }[state.sort] || ((a, b) => compareDate(b.date_uploaded, a.date_uploaded));
}

function clearFilters() {
  state.query = "";
  state.filters = { class_name: "", content_type: "", priority: "", status: "" };
  elements.search.value = "";
  elements.classFilter.value = "";
  elements.typeFilter.value = "";
  elements.priorityFilter.value = "";
  elements.statusFilter.value = "";
  applyFilters();
}

function restorePreferences() {
  try {
    const saved = JSON.parse(localStorage.getItem("digischool-view-preferences") || "{}");
    state.sort = ["newest", "oldest", "title", "views", "due_date"].includes(saved.sort) ? saved.sort : "newest";
    state.pageSize = [9, 18, 36].includes(saved.pageSize) ? saved.pageSize : 9;
    state.view = saved.view === "table" ? "table" : "grid";
    $("sortSelect").value = state.sort;
    $("pageSizeSelect").value = String(state.pageSize);
    setView(state.view);
  } catch {
    localStorage.removeItem("digischool-view-preferences");
  }
}

function persistPreferences() {
  localStorage.setItem("digischool-view-preferences", JSON.stringify({
    sort: state.sort,
    pageSize: state.pageSize,
    view: state.view,
  }));
}

function updateFilterCount() {
  const count = Object.values(state.filters).filter(Boolean).length + (state.query ? 1 : 0);
  const badge = $("filterCount");
  badge.hidden = count === 0;
  badge.textContent = count;
}

function renderRecords() {
  const total = state.filtered.length;
  const pages = Math.max(1, Math.ceil(total / state.pageSize));
  state.page = Math.min(state.page, pages);
  const start = (state.page - 1) * state.pageSize;
  const records = state.filtered.slice(start, start + state.pageSize);

  $("resultSummary").textContent = total ? `${total} ${total === 1 ? "record" : "records"} found` : "No records found";
  $("paginationInfo").textContent = total ? `Showing ${start + 1}-${Math.min(start + state.pageSize, total)} of ${total}` : "No records";

  if (!records.length) {
    elements.grid.innerHTML = emptyState("No matching content", "Try changing your search or clearing the filters.");
    elements.table.innerHTML = `<tr><td colspan="7">${emptyState("No matching content", "Try changing your search or clearing the filters.")}</td></tr>`;
  } else {
    elements.grid.innerHTML = records.map(recordCard).join("");
    elements.table.innerHTML = records.map(recordRow).join("");
  }

  renderPagination(pages);
}

function recordCard(item) {
  const type = item.content_type || "content";
  const due = item.due_date ? formatDate(item.due_date) : "No deadline";
  return `<article class="record-card">
    <div class="record-top"><label class="record-select"><input type="checkbox" class="record-checkbox" data-id="${item.content_id}" ${state.selectedIds.has(item.content_id) ? "checked" : ""} aria-label="Select ${escapeHtml(item.title)}"><span class="type-icon ${type}"><i class="${typeIcon(type)}"></i></span></label><span class="status-badge ${item.status || "published"}">${escapeHtml(item.status || "published")}</span></div>
    <div class="record-body"><span class="record-type">${escapeHtml(titleCase(type))}</span><h3>${escapeHtml(item.title)}</h3><p>${escapeHtml(item.description || "No description provided.")}</p></div>
    <div class="record-meta"><span><i class="fa-solid fa-school"></i>${escapeHtml(item.class_name)}</span><span><i class="fa-solid fa-book"></i>${escapeHtml(item.subject || "General")}</span></div>
    <div class="record-footer"><div><span class="priority-dot ${item.priority || "medium"}"></span>${escapeHtml(titleCase(item.priority || "medium"))}<small>${due}</small></div><div class="record-actions">
      <button data-action="view" data-id="${item.content_id}" title="View details"><i class="fa-solid fa-eye"></i></button>
      <button data-action="notify" data-id="${item.content_id}" title="Notify"><i class="fa-solid fa-bell"></i></button>
      <button data-action="edit" data-id="${item.content_id}" title="Edit"><i class="fa-solid fa-pen"></i></button>
      <button class="danger" data-action="delete" data-id="${item.content_id}" title="Delete"><i class="fa-solid fa-trash"></i></button>
    </div></div>
  </article>`;
}

function recordRow(item) {
  return `<tr>
    <td><input type="checkbox" class="record-checkbox" data-id="${item.content_id}" ${state.selectedIds.has(item.content_id) ? "checked" : ""} aria-label="Select ${escapeHtml(item.title)}"></td>
    <td><div class="table-content"><span class="type-icon small ${item.content_type}"><i class="${typeIcon(item.content_type)}"></i></span><div><strong>${escapeHtml(item.title)}</strong><span>${escapeHtml(item.subject || "General")} · ${escapeHtml(item.teacher_id)}</span></div></div></td>
    <td>${escapeHtml(item.class_name)}</td><td>${escapeHtml(titleCase(item.content_type))}</td>
    <td><span class="priority-label ${item.priority || "medium"}">${escapeHtml(titleCase(item.priority || "medium"))}</span></td>
    <td><span class="status-badge ${item.status || "published"}">${escapeHtml(item.status || "published")}</span></td>
    <td>${formatDate(item.date_uploaded)}</td>
    <td><div class="table-actions"><button data-action="view" data-id="${item.content_id}" title="View details"><i class="fa-solid fa-eye"></i></button><button data-action="notify" data-id="${item.content_id}" title="Notify"><i class="fa-solid fa-bell"></i></button><button data-action="edit" data-id="${item.content_id}" title="Edit"><i class="fa-solid fa-pen"></i></button><button class="danger" data-action="delete" data-id="${item.content_id}" title="Delete"><i class="fa-solid fa-trash"></i></button></div></td>
  </tr>`;
}

function renderPagination(pages) {
  let html = `<button ${state.page === 1 ? "disabled" : ""} data-page="${state.page - 1}"><i class="fa-solid fa-chevron-left"></i></button>`;
  for (let page = 1; page <= pages; page++) {
    if (page === 1 || page === pages || Math.abs(page - state.page) <= 1) {
      html += `<button class="${page === state.page ? "active" : ""}" data-page="${page}">${page}</button>`;
    } else if (page === state.page - 2 || page === state.page + 2) {
      html += `<span>…</span>`;
    }
  }
  html += `<button ${state.page === pages ? "disabled" : ""} data-page="${state.page + 1}"><i class="fa-solid fa-chevron-right"></i></button>`;
  elements.pagination.innerHTML = html;
}

function handlePagination(event) {
  const button = event.target.closest("[data-page]");
  if (!button || button.disabled) return;
  state.page = Number(button.dataset.page);
  renderRecords();
  document.querySelector("#content").scrollIntoView({ behavior: "smooth", block: "start" });
}

function setView(view) {
  state.view = view;
  $("gridViewBtn").classList.toggle("active", view === "grid");
  $("tableViewBtn").classList.toggle("active", view === "table");
  elements.grid.hidden = view !== "grid";
  elements.tableWrap.hidden = view !== "table";
  persistPreferences();
}

function renderMetrics() {
  const views = state.contents.reduce((sum, item) => sum + (Number(item.views) || 0), 0);
  const teachers = new Set(state.contents.map((item) => item.teacher_id).filter(Boolean)).size;
  const upcoming = state.contents.filter((item) => item.due_date && new Date(`${item.due_date}T23:59:59`) >= new Date()).length;
  $("statTotal").textContent = state.contents.length;
  $("statTotalMeta").textContent = `${state.contents.filter((item) => item.status === "published").length} published records`;
  $("statViews").textContent = formatNumber(views);
  $("statTeachers").textContent = teachers;
  $("statTeachersMeta").textContent = `${state.contents.filter((item) => item.content_type === "homework").length} homework records`;
  $("statUpcoming").textContent = upcoming;
}

function renderAnalytics() {
  const publishedOnly = $("chartPeriod").value === "published";
  const records = publishedOnly ? state.contents.filter((item) => item.status === "published") : state.contents;
  const counts = {};
  records.forEach((item) => counts[item.content_type || "other"] = (counts[item.content_type || "other"] || 0) + 1);
  const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const total = records.length || 1;
  const palette = ["#2563eb", "#7c3aed", "#0f766e", "#d97706", "#db2777", "#0891b2"];
  let cursor = 0;
  const segments = entries.map(([type, count], index) => {
    const start = cursor;
    cursor += count / total * 100;
    return `${palette[index % palette.length]} ${start}% ${cursor}%`;
  });
  $("contentDonut").style.background = segments.length ? `conic-gradient(${segments.join(",")})` : "#e2e8f0";
  $("donutTotal").textContent = records.length;
  $("typeLegend").innerHTML = entries.length ? entries.map(([type, count], index) =>
    `<div><span class="legend-dot" style="background:${palette[index % palette.length]}"></span><span>${escapeHtml(titleCase(type))}</span><strong>${count}</strong><small>${Math.round(count / total * 100)}%</small></div>`
  ).join("") : "<p class='muted'>No records available.</p>";
}

function renderInsights() {
  const typeCounts = {};
  state.contents.forEach((item) => typeCounts[item.content_type] = (typeCounts[item.content_type] || 0) + 1);
  const topType = Object.entries(typeCounts).sort((a, b) => b[1] - a[1])[0];
  const classes = new Set(state.contents.map((item) => item.class_name).filter(Boolean)).size;
  const recent = [...state.contents].sort((a, b) => String(b.date_uploaded).localeCompare(String(a.date_uploaded))).slice(0, 3);
  const recentDate = recent[0]?.date_uploaded ? formatDate(recent[0].date_uploaded) : "No recent uploads";
  $("insightList").innerHTML = `
    <div class="insight-item"><span class="insight-icon blue"><i class="fa-solid fa-chart-simple"></i></span><div><strong>${topType ? titleCase(topType[0]) : "No"} is the leading type</strong><p>${topType ? `${topType[1]} records in the current library.` : "Add records to generate insights."}</p></div></div>
    <div class="insight-item"><span class="insight-icon violet"><i class="fa-solid fa-users-viewfinder"></i></span><div><strong>${classes} active classes</strong><p>Content is distributed across the school workspace.</p></div></div>
    <div class="insight-item"><span class="insight-icon green"><i class="fa-solid fa-clock-rotate-left"></i></span><div><strong>Latest activity</strong><p>${escapeHtml(recentDate)} · ${recent[0]?.title ? escapeHtml(recent[0].title) : "No updates yet"}</p></div></div>`;
}

function renderDeadlines() {
  const deadlines = state.upcoming.length ? state.upcoming : state.contents.filter((item) => item.due_date);
  const records = deadlines.sort((a, b) => String(a.due_date).localeCompare(String(b.due_date))).slice(0, 4);
  $("deadlineList").innerHTML = records.length ? records.map((item) => {
    const date = new Date(`${item.due_date}T00:00:00`);
    return `<div class="deadline-item"><div class="date-box"><strong>${date.getDate()}</strong><span>${date.toLocaleString("en", { month: "short" })}</span></div><div><strong>${escapeHtml(item.title)}</strong><p>${escapeHtml(item.class_name)} · ${escapeHtml(item.subject || "General")}</p></div><span class="priority-label ${item.priority || "medium"}">${escapeHtml(titleCase(item.priority || "medium"))}</span></div>`;
  }).join("") : `<div class="empty-state compact"><i class="fa-solid fa-calendar-check"></i><p>No upcoming deadlines</p></div>`;
}

function handleRecordAction(event) {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const id = Number(button.dataset.id);
  const item = state.contents.find((record) => record.content_id === id);
  if (button.dataset.action === "view" && item) openDetailDrawer(item);
  if (button.dataset.action === "edit" && item) openContentModal(item);
  if (button.dataset.action === "delete") {
    state.selectedId = id;
    $("deleteTitle").textContent = "Delete this record?";
    $("confirmDeleteBtn").textContent = "Delete record";
    openModal("deleteModal");
  }

  function handleSelectionChange(event) {
    const checkbox = event.target.closest(".record-checkbox");
    if (!checkbox) return;
    const id = Number(checkbox.dataset.id);
    if (checkbox.checked) state.selectedIds.add(id);
    else state.selectedIds.delete(id);
    updateSelectionUI();
  }

  function toggleSelectAll(event) {
    const visibleIds = state.filtered.slice((state.page - 1) * state.pageSize, state.page * state.pageSize).map((item) => item.content_id);
    visibleIds.forEach((id) => event.target.checked ? state.selectedIds.add(id) : state.selectedIds.delete(id));
    renderRecords();
    updateSelectionUI();
  }

  function clearSelection() {
    state.selectedIds.clear();
    renderRecords();
    updateSelectionUI();
  }

  function updateSelectionUI() {
    const count = state.selectedIds.size;
    $("bulkActionBar").hidden = count === 0;
    $("selectedCount").textContent = count;
    const visibleIds = state.filtered.slice((state.page - 1) * state.pageSize, state.page * state.pageSize).map((item) => item.content_id);
    $("selectAllCheckbox").checked = visibleIds.length > 0 && visibleIds.every((id) => state.selectedIds.has(id));
    $("selectAllCheckbox").indeterminate = visibleIds.some((id) => state.selectedIds.has(id)) && !$("selectAllCheckbox").checked;
  }

  function openBulkDelete() {
    if (!state.selectedIds.size) return;
    state.selectedId = null;
    $("deleteTitle").textContent = `Delete ${state.selectedIds.size} selected records?`;
    $("confirmDeleteBtn").textContent = "Delete selected";
    openModal("deleteModal");
  }

  async function openDetailDrawer(item) {
    openDrawer();
    $("drawerTitle").textContent = item.title;
    $("drawerContent").innerHTML = `<div class="drawer-loading"><span class="loader"></span><p>Loading current record...</p></div>`;
    try {
      const current = await ApiService.get(`/schools/${item.content_id}`);
      const attachments = (current.attachment_urls || []).map((url) => `<a href="${escapeAttr(url)}" target="_blank" rel="noopener"><i class="fa-solid fa-link"></i> ${escapeHtml(url)}</a>`).join("");
      const tags = (current.tags || []).map((tag) => `<span class="drawer-tag">${escapeHtml(tag)}</span>`).join("");
      $("drawerContent").innerHTML = `
        <div class="drawer-status"><span class="status-badge ${current.status || "published"}">${escapeHtml(current.status || "published")}</span><span class="priority-label ${current.priority || "medium"}">${escapeHtml(titleCase(current.priority || "medium"))}</span></div>
        <dl class="detail-list">
          <div><dt>Type</dt><dd>${escapeHtml(titleCase(current.content_type))}</dd></div>
          <div><dt>Class</dt><dd>${escapeHtml(current.class_name)}</dd></div>
          <div><dt>Subject</dt><dd>${escapeHtml(current.subject || "General")}</dd></div>
          <div><dt>Teacher</dt><dd>${escapeHtml(current.teacher_id)}</dd></div>
          <div><dt>Uploaded</dt><dd>${formatDate(current.date_uploaded)}</dd></div>
          <div><dt>Due date</dt><dd>${formatDate(current.due_date)}</dd></div>
          <div><dt>Views</dt><dd>${formatNumber(current.views || 0)}</dd></div>
        </dl>
        <div class="drawer-section"><h3>Description</h3><p>${escapeHtml(current.description || "No description provided.")}</p></div>
        ${tags ? `<div class="drawer-section"><h3>Tags</h3><div>${tags}</div></div>` : ""}
        ${attachments ? `<div class="drawer-section"><h3>Attachments</h3><div class="drawer-links">${attachments}</div></div>` : ""}
        <div class="drawer-actions"><button class="btn btn-secondary" data-drawer-action="edit" data-id="${current.content_id}"><i class="fa-solid fa-pen"></i> Edit</button><button class="btn btn-primary" data-drawer-action="notify" data-id="${current.content_id}"><i class="fa-solid fa-bell"></i> Notify</button></div>`;
      $("drawerContent").querySelectorAll("[data-drawer-action]").forEach((button) => {
        button.addEventListener("click", () => {
          closeDetailDrawer();
          const actionItem = state.contents.find((record) => record.content_id === Number(button.dataset.id));
          if (button.dataset.drawerAction === "edit") openContentModal(actionItem);
          else {
            state.selectedId = actionItem.content_id;
            openModal("notifyModal");
          }
        });
      });
      const localItem = state.contents.find((record) => record.content_id === current.content_id);
      if (localItem) localItem.views = (Number(localItem.views) || 0) + 1;
    } catch (error) {
      $("drawerContent").innerHTML = errorState("Could not load record details", error.message);
    }
  }

  function openDrawer() {
    $("detailDrawer").classList.add("open");
    $("detailDrawer").setAttribute("aria-hidden", "false");
    $("drawerOverlay").classList.add("visible");
  }

  function closeDetailDrawer() {
    $("detailDrawer").classList.remove("open");
    $("detailDrawer").setAttribute("aria-hidden", "true");
    $("drawerOverlay").classList.remove("visible");
  }
  if (button.dataset.action === "notify") {
    state.selectedId = id;
    openModal("notifyModal");
  }
}

function openContentModal(item = null) {
  state.editingId = item?.content_id || null;
  $("modalTitle").textContent = item ? "Edit content" : "Add content";
  $("saveContentBtn").textContent = item ? "Save changes" : "Save content";
  const form = $("contentForm");
  form.reset();
  if (item) {
    ["teacher_id", "class_name", "subject", "content_type", "priority", "status", "due_date", "title", "description"].forEach((name) => {
      form.elements[name].value = item[name] ?? "";
    });
    form.elements.tags.value = (item.tags || []).join(", ");
    form.elements.attachment_urls.value = (item.attachment_urls || []).join(", ");
  }
  openModal("contentModal");
}

async function saveContent(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = Object.fromEntries(new FormData(form).entries());
  payload.tags = payload.tags ? payload.tags.split(",").map((tag) => tag.trim()).filter(Boolean) : [];
  payload.attachment_urls = payload.attachment_urls ? payload.attachment_urls.split(",").map((url) => url.trim()).filter(Boolean) : [];
  payload.due_date = payload.due_date || null;

  const button = $("saveContentBtn");
  button.disabled = true;
  button.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Saving...';
  try {
    if (state.editingId) await ApiService.put(`/schools/${state.editingId}`, payload);
    else await ApiService.post("/schools/", payload);
    closeModal("contentModal");
    showToast(state.editingId ? "Content updated successfully." : "Content added successfully.", "success");
    await loadData();
  } catch (error) {
    showToast(error.message || "Could not save the record.", "error");
  } finally {
    button.disabled = false;
    button.textContent = state.editingId ? "Save changes" : "Save content";
  }
}

async function importBulk() {
  const button = $("submitBulkBtn");
  try {
    const records = JSON.parse($("bulkJson").value);
    if (!Array.isArray(records) || !records.length) throw new Error("Provide a non-empty JSON array.");
    button.disabled = true;
    button.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Importing...';
    const result = await ApiService.post("/schools/bulk", { contents: records });
    closeModal("bulkModal");
    $("bulkJson").value = "";
    showToast(`Imported ${result.successful ?? records.length} records.`, "success");
    await loadData();
  } catch (error) {
    showToast(error.message || "Bulk import failed.", "error");
  } finally {
    button.disabled = false;
    button.innerHTML = '<i class="fa-solid fa-upload"></i> Import records';
  }
}

async function sendNotification() {
  if (!state.selectedId) return;
  const button = $("sendNotifyBtn");
  button.disabled = true;
  try {
    await ApiService.post("/schools/notify", {
      content_id: state.selectedId,
      recipient_type: $("notifyAudience").value,
      message: $("notifyMessage").value.trim() || "New school content is available for review.",
    });
    closeModal("notifyModal");
    $("notifyMessage").value = "";
    showToast("Notification sent successfully.", "success");
  } catch (error) {
    showToast(error.message || "Notification could not be sent.", "error");
  } finally {
    button.disabled = false;
  }
}

async function deleteRecord() {
  if (!state.selectedId && !state.selectedIds.size) return;
  const button = $("confirmDeleteBtn");
  button.disabled = true;
  try {
    if (state.selectedIds.size) {
      await ApiService.post("/schools/bulk/delete", { content_ids: [...state.selectedIds] });
      state.selectedIds.clear();
    } else {
      await ApiService.delete(`/schools/${state.selectedId}`);
    }
    closeModal("deleteModal");
    showToast("Selected records deleted successfully.", "success");
    updateSelectionUI();
    await loadData();
  } catch (error) {
    showToast(error.message || "Could not delete the record.", "error");
  } finally {
    button.disabled = false;
  }
}

function exportCsv() {
  if (!state.filtered.length) {
    showToast("There are no records to export.", "warning");
    return;
  }
  const columns = ["content_id", "title", "class_name", "subject", "content_type", "priority", "status", "teacher_id", "date_uploaded", "due_date", "views"];
  const csv = [columns.join(","), ...state.filtered.map((item) => columns.map((column) => csvValue(item[column])).join(","))].join("\n");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  link.download = `digischool-content-${new Date().toISOString().slice(0, 10)}.csv`;
  link.click();
  URL.revokeObjectURL(link.href);
  showToast(`Exported ${state.filtered.length} records.`, "success");
}

function openModal(id) {
  const modal = $(id);
  modal.hidden = false;
  requestAnimationFrame(() => modal.classList.add("visible"));
  modal.querySelector("input, textarea, select, button")?.focus();
}

function closeModal(id) {
  const modal = $(id);
  modal.classList.remove("visible");
  setTimeout(() => { modal.hidden = true; }, 180);
}

function toggleSidebar() {
  $("sidebar").classList.toggle("open");
  $("sidebarOverlay").classList.toggle("visible");
}

function showToast(message, type = "success") {
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.innerHTML = `<i class="fa-solid ${type === "error" ? "fa-circle-exclamation" : type === "warning" ? "fa-triangle-exclamation" : "fa-circle-check"}"></i><span>${escapeHtml(message)}</span>`;
  elements.toastRegion.appendChild(toast);
  setTimeout(() => {
    toast.classList.add("leaving");
    setTimeout(() => toast.remove(), 240);
  }, 3500);
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(`${value}T00:00:00`);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString("en", { day: "numeric", month: "short", year: "numeric" });
}

function formatNumber(value) {
  return new Intl.NumberFormat("en", { notation: value >= 10000 ? "compact" : "standard" }).format(value);
}

function titleCase(value = "") {
  return value.replaceAll("_", " ").replace(/\b\w/g, (character) => character.toUpperCase());
}

function typeIcon(type = "") {
  return { homework: "fa-solid fa-book-open", notes: "fa-solid fa-note-sticky", announcement: "fa-solid fa-bullhorn", assignment: "fa-solid fa-list-check", exam: "fa-solid fa-file-circle-check", event: "fa-solid fa-calendar-days" }[type] || "fa-solid fa-file-lines";
}

function csvValue(value) {
  const text = value == null ? "" : String(value);
  return `"${text.replaceAll('"', '""')}"`;
}

function escapeHtml(value = "") {
  return String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
}

function emptyState(title, message) {
  return `<div class="empty-state"><span><i class="fa-solid fa-inbox"></i></span><h3>${escapeHtml(title)}</h3><p>${escapeHtml(message)}</p></div>`;
}

function errorState(title, message) {
  return `<div class="empty-state error"><span><i class="fa-solid fa-cloud-arrow-down"></i></span><h3>${escapeHtml(title)}</h3><p>${escapeHtml(message)}</p><button class="btn btn-secondary" onclick="location.reload()">Try again</button></div>`;
}
