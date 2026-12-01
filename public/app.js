const COLOR_MAP = {
  "Marrón": "#8b5a2b",
  "Rosa": "#f472b6",
  "Negro": "#18181b",
  "Blanco": "#f8fafc",
  "Naranja": "#fb923c",
  "Amarillo": "#facc15",
  "Verde": "#22c55e",
  "Azul": "#3b82f6",
  "Rojo": "#ef4444",
  "Carbón": "#374151",
  "Gris pizarra": "#64748b",
  "Marfil": "#fef3c7",
  "Púrpura": "#9333ea",
  "Índigo": "#4f46e5",
  "Cia": "#06b6d4",
  "Cian": "#06b6d4",
  "Azul Marino": "#1e3a8a",
  "Verde Bosque": "#14532d",
  "Esmeralda": "#10b981",
  "Mostaza": "#ca8a04",
  "Cobre": "#b45309",
  "Granate": "#881337",
  "Carmesí": "#be123c",
  "Gris": "#9ca3af",
  "Dorado": "#eab308",
  "Morado": "#7e22ce",
  "Plateado": "#cbd5e1"
};

const state = {
  wrapped: null,
  mode: "stories",
  slideIndex: 0,
  totalSlides: 8,
  explorerTab: "books",
  isStandalone: Boolean(window.__EMBEDDED_WRAPPED__),
  lastPngUrl: null,
  lastPngFile: null
};

const el = (id) => document.getElementById(id);

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatNumber(n) {
  return new Intl.NumberFormat("es-ES").format(n || 0);
}

function initials(name) {
  return String(name || "?")
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0] || "")
    .join("")
    .toUpperCase();
}

function renderBookCover(book) {
  const title = escapeHtml(book.title);
  if (book.cover_url) {
    return `<div class="mini-cover" title="${title}"><img src="${escapeHtml(book.cover_url)}" alt="${title}" loading="lazy" onerror="this.parentElement.innerHTML='<div class=cover-fallback>${title}</div>'" /></div>`;
  }
  return `<div class="mini-cover" title="${title}"><div class="cover-fallback">${title}</div></div>`;
}

function setStatusText(wrapped) {
  if (!wrapped.synced_at) {
    el("sync-status").textContent = "Sin sincronizar";
    return;
  }
  const dt = new Date(wrapped.synced_at);
  const formatted = Number.isNaN(dt.getTime())
    ? wrapped.synced_at
    : dt.toLocaleString("es-ES", { dateStyle: "medium", timeStyle: "short" });
  el("sync-status").textContent = `Actualizado: ${formatted}`;
}

function populateControls(wrapped) {
  const yearSelect = el("year-select");
  yearSelect.innerHTML = (wrapped.available_years || [wrapped.year])
    .map((y) => `<option value="${y}" ${y === wrapped.year ? "selected" : ""}>Wrapped ${y}</option>`)
    .join("");

  const genreSelect = el("filter-genre");
  const genres = wrapped.genres?.breakdown || [];
  genreSelect.innerHTML = `<option value="">Todos los géneros</option>` +
    genres.map((g) => `<option value="${escapeHtml(g.name)}">${escapeHtml(g.name)} (${g.count})</option>`).join("");

  if (state.isStandalone) {
    el("btn-sync").classList.add("hidden");
    el("btn-export").classList.add("hidden");
    yearSelect.disabled = true;
  }
}

function buildSlides(w) {
  const s = w.summary;
  const g = w.genres;
  const a = w.authors;
  const sr = w.series;
  const dna = w.dna;
  const rec = w.records;
  const allBooks = w.books || [];

  const deltaText = s.delta_prev_year === null
    ? ""
    : s.delta_prev_year > 0
      ? `+${s.delta_prev_year} respecto a ${w.year - 1}`
      : s.delta_prev_year < 0
        ? `${s.delta_prev_year} respecto a ${w.year - 1}`
        : `Igual que en ${w.year - 1}`;

  // SLIDE 1: PORTADA CON TODAS LAS PORTADAS DEL AÑO
  const slide1 = `
    <div>
      <span class="slide-kicker">Capítulo 01 · Tu año en libros</span>
      <h1 class="slide-title">Tu Book Wrapped ${w.year}</h1>
      <p class="slide-subtitle">
        ${s.total_unique_books === 0
          ? `Todavía no hay libros marcados como "Leído" con fecha de ${w.year}.`
          : `Un viaje por las ${formatNumber(s.total_pages)} páginas y ${s.total_unique_books} historias que te acompañaron este año.`}
      </p>
    </div>
    <div class="hero-stats">
      <div class="stat-tile">
        <div class="stat-value">${s.total_unique_books}</div>
        <div class="stat-label">Libros leídos</div>
        ${deltaText ? `<div class="stat-note">${escapeHtml(deltaText)}</div>` : ""}
      </div>
      <div class="stat-tile">
        <div class="stat-value">${formatNumber(s.total_pages)}</div>
        <div class="stat-label">Páginas totales</div>
        <div class="stat-note">Media: ${s.avg_pages} págs/libro</div>
      </div>
      <div class="stat-tile">
        <div class="stat-value">${s.avg_rating ? `${s.avg_rating} 🌻` : "—"}</div>
        <div class="stat-label">Valoración media</div>
        <div class="stat-note">${s.favorites_count} favoritos</div>
      </div>
    </div>
    <div>
      <div class="cover-wall-label">Todas tus portadas de ${w.year} (${allBooks.length})</div>
      <div class="cover-wall">
        ${allBooks.map(renderBookCover).join("")}
      </div>
    </div>
  `;

  // SLIDE 2: RITMO MENSUAL
  const maxMonthBooks = Math.max(1, ...w.monthly.map((m) => m.books));
  const slide2 = `
    <div>
      <span class="slide-kicker">Capítulo 02 · Tu ritmo</span>
      <h2 class="slide-title">${w.best_month ? `${w.best_month.name} fue tu mes imparable` : "Tu calendario lector"}</h2>
      <p class="slide-subtitle">
        ${w.best_month
          ? `En ${w.best_month.name} devoraste ${w.best_month.books} libro(s) (${formatNumber(w.best_month.pages)} páginas).`
          : "Aquí verás cómo se reparten tus lecturas mes a mes."}
      </p>
    </div>
    <div class="month-chart">
      ${w.monthly.map((m) => {
        const pct = m.books > 0 ? Math.max(14, Math.round((m.books / maxMonthBooks) * 100)) : 4;
        return `
          <div class="month-col" title="${escapeHtml(m.name)}: ${m.books} libros (${formatNumber(m.pages)} págs)">
            <span class="month-count">${m.books || ""}</span>
            <div class="month-bar ${m.books === 0 ? "empty" : ""}" style="height:${pct}%"></div>
            <span class="month-label">${escapeHtml(m.name.slice(0, 3))}</span>
          </div>
        `;
      }).join("")}
    </div>
    <div class="hero-stats">
      <div class="stat-tile">
        <div class="stat-value">${w.monthly.filter((m) => m.books > 0).length}/12</div>
        <div class="stat-label">Meses con lecturas terminadas</div>
      </div>
      <div class="stat-tile">
        <div class="stat-value">${s.reread_count}</div>
        <div class="stat-label">Relecturas registradas</div>
      </div>
    </div>
  `;

  // SLIDE 3: GÉNEROS
  const topGenre = g.top_genre;
  const maxGenre = Math.max(1, ...(g.breakdown || []).map((x) => x.count));
  const slide3 = `
    <div>
      <span class="slide-kicker">Capítulo 03 · Tus géneros</span>
      <h2 class="slide-title">${topGenre ? `${escapeHtml(topGenre.name)} mandó en tu estantería` : "Sin géneros etiquetados"}</h2>
      <p class="slide-subtitle">
        ${topGenre
          ? `Exploraste ${g.total_distinct} género(s) distintos. ${escapeHtml(topGenre.name)} apareció en ${topGenre.count} libro(s) (${topGenre.percentage}%).`
          : "Añade relaciones de género en Notion para ver este desglose."}
      </p>
    </div>
    <div class="rank-list">
      ${(g.breakdown || []).slice(0, 6).map((item, idx) => `
        <div class="rank-item">
          <div class="rank-head">
            <span>#${idx + 1} · ${escapeHtml(item.name)}</span>
            <span class="rank-meta">${item.count} libros (${item.percentage}%) · ${formatNumber(item.pages)} págs</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.round((item.count / maxGenre) * 100)}%"></div></div>
        </div>
      `).join("") || `<div class="rank-item">No hay géneros registrados este año.</div>`}
    </div>
    <div class="rank-meta">${g.untagged_books > 0 ? `* ${g.untagged_books} libro(s) sin género asignado.` : ""}</div>
  `;

  // SLIDE 4: AUTORES
  const slide4 = `
    <div>
      <span class="slide-kicker">Capítulo 04 · Tus autores</span>
      <h2 class="slide-title">${a.total_distinct} voces distintas este año</h2>
      <p class="slide-subtitle">
        Descubriste <strong>${a.new_count}</strong> autor(es) nuevo(s), volviste a <strong>${a.returning_count}</strong> que ya conocías de antes y repetiste autor dentro del mismo año con <strong>${a.multi_in_year_count}</strong>.
      </p>
    </div>
    <div class="hero-stats">
      <div class="stat-tile">
        <div class="stat-value">${a.new_count}</div>
        <div class="stat-label">Autores nuevos</div>
      </div>
      <div class="stat-tile">
        <div class="stat-value">${a.returning_count}</div>
        <div class="stat-label">Repetidos (de antes)</div>
      </div>
      <div class="stat-tile">
        <div class="stat-value">${a.multi_in_year_count}</div>
        <div class="stat-label">Con 2+ libros en ${w.year}</div>
      </div>
    </div>
    <div class="author-grid">
      ${(a.all || []).slice(0, 6).map((au) => `
        <div class="author-card">
          <div class="avatar">
            ${au.avatar_url ? `<img src="${escapeHtml(au.avatar_url)}" alt="${escapeHtml(au.name)}" onerror="this.remove()" />` : escapeHtml(initials(au.name))}
          </div>
          <div>
            <div style="font-weight:800;font-size:0.95rem">${escapeHtml(au.name)}</div>
            <div class="rank-meta">${au.books_in_year} libro(s) · ${formatNumber(au.pages_in_year)} págs</div>
            <span class="pill ${au.is_new ? "new" : "returning"}">${au.is_new ? "Nuevo" : "Repetido"}</span>
          </div>
        </div>
      `).join("")}
    </div>
  `;

  // SLIDE 5: SAGAS / SERIES
  const slide5 = `
    <div>
      <span class="slide-kicker">Capítulo 05 · Sagas y Series</span>
      <h2 class="slide-title">${sr.total_touched} saga(s) en tu año</h2>
      <p class="slide-subtitle">
        Empezaste <strong>${sr.started_count}</strong> saga(s), terminaste <strong>${sr.finished_count}</strong> y mantienes <strong>${sr.ongoing_count}</strong> en curso.
      </p>
    </div>
    <div class="hero-stats">
      <div class="stat-tile">
        <div class="stat-value">${sr.started_count}</div>
        <div class="stat-label">Empezadas en ${w.year}</div>
      </div>
      <div class="stat-tile">
        <div class="stat-value">${sr.finished_count}</div>
        <div class="stat-label">Terminadas en ${w.year}</div>
      </div>
      <div class="stat-tile">
        <div class="stat-value">${sr.ongoing_count}</div>
        <div class="stat-label">Siguen abiertas</div>
      </div>
    </div>
    <div class="series-grid">
      ${(sr.all || []).slice(0, 6).map((ser) => `
        <div class="series-card">
          <div class="rank-head">
            <span>${escapeHtml(ser.name)}</span>
            <span class="pill ${ser.finished_in_year ? "finished" : "new"}">${escapeHtml(ser.lifecycle)}</span>
          </div>
          <div class="rank-meta">
            ${ser.read_up_to_year_count} de ${ser.total_books} libros leídos (${ser.progress_pct}%)
            ${ser.numbers_read_in_year.length ? ` · En ${w.year}: #${ser.numbers_read_in_year.join(", #")}` : ""}
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${ser.progress_pct}%"></div></div>
        </div>
      `).join("") || `<div class="series-card">No leíste libros pertenecientes a sagas en ${w.year}.</div>`}
    </div>
  `;

  // SLIDE 6: ADN LECTOR
  const topTone = dna.tones?.[0]?.name || "—";
  const topPace = dna.paces?.[0]?.name || "—";
  const topNarrator = dna.narrators?.[0]?.name || "—";
  const topPub = dna.publishers?.[0]?.name || "—";

  const slide6 = `
    <div>
      <span class="slide-kicker">Capítulo 06 · Tu ADN Lector</span>
      <h2 class="slide-title">Así sonaron tus lecturas</h2>
      <p class="slide-subtitle">Tono, ritmo, idioma, editoriales y la paleta de colores de tus portadas.</p>
    </div>
    <div class="dna-grid">
      <div class="stat-tile">
        <div class="stat-label">Tono dominante</div>
        <div class="stat-value" style="font-size:1.55rem">${escapeHtml(topTone)}</div>
        <div class="stat-note">${dna.tones.slice(1, 3).map((x) => escapeHtml(x.name)).join(" · ")}</div>
      </div>
      <div class="stat-tile">
        <div class="stat-label">Ritmo favorito</div>
        <div class="stat-value" style="font-size:1.55rem">${escapeHtml(topPace)}</div>
        <div class="stat-note">Narrador: ${escapeHtml(topNarrator)}</div>
      </div>
      <div class="stat-tile">
        <div class="stat-label">Idioma</div>
        <div class="stat-value" style="font-size:1.55rem">${s.spanish_books} ES · ${s.english_books} EN</div>
        <div class="stat-note">Editorial top: ${escapeHtml(topPub)}</div>
      </div>
    </div>
    <div>
      <div class="rank-meta" style="margin-bottom:6px">Paleta de colores de tus libros</div>
      <div class="swatch-row">
        ${(dna.colors || []).map((c) => `
          <span class="swatch-chip">
            <span class="swatch-dot" style="background:${COLOR_MAP[c.name] || "#94a3b8"}"></span>
            ${escapeHtml(c.name)} (${c.count})
          </span>
        `).join("") || `<span class="rank-meta">Sin colores registrados</span>`}
      </div>
    </div>
  `;

  // SLIDE 7: RÉCORDS Y SALÓN DE LA FAMA
  const hall = w.hall_of_fame || [];
  const slide7 = `
    <div>
      <span class="slide-kicker">Capítulo 07 · Récords & Salón de la Fama</span>
      <h2 class="slide-title">Tus joyas de ${w.year}</h2>
      <p class="slide-subtitle">${hall.length} lectura(s) alcanzaron el estatus de Favorito o 🌻🌻🌻🌻🌻.</p>
    </div>
    <div class="dna-grid">
      <div class="stat-tile">
        <div class="stat-label">Libro más largo</div>
        <div class="stat-value" style="font-size:1.2rem">${rec.longest ? escapeHtml(rec.longest.title) : "—"}</div>
        <div class="stat-note">${rec.longest?.pages ? `${formatNumber(rec.longest.pages)} páginas` : ""}</div>
      </div>
      <div class="stat-tile">
        <div class="stat-label">Libro más corto</div>
        <div class="stat-value" style="font-size:1.2rem">${rec.shortest ? escapeHtml(rec.shortest.title) : "—"}</div>
        <div class="stat-note">${rec.shortest?.pages ? `${formatNumber(rec.shortest.pages)} páginas` : ""}</div>
      </div>
      <div class="stat-tile">
        <div class="stat-label">Publicación más antigua</div>
        <div class="stat-value" style="font-size:1.2rem">${rec.oldest_published ? escapeHtml(rec.oldest_published.title) : "—"}</div>
        <div class="stat-note">${rec.oldest_published?.published_date ? rec.oldest_published.published_date.slice(0, 4) : ""}</div>
      </div>
    </div>
    <div class="cover-strip">
      ${hall.length ? hall.map(renderBookCover).join("") : `<div class="rank-meta">Marca libros como Favorito o con 5 girasoles para verlos aquí.</div>`}
    </div>
  `;

  // SLIDE 8: TARJETA FINAL
  const slide8 = `
    <div>
      <span class="slide-kicker">Capítulo 08 · Tu Resumen Compartible</span>
      <h2 class="slide-title">Book Wrapped ${w.year}</h2>
      <p class="slide-subtitle">Guarda tu tarjeta resumen como imagen o explora todos tus libros al detalle.</p>
    </div>
    <div class="share-box">
      <div class="summary-poster">
        <div style="font-weight:900;font-size:1.2rem;color:var(--accent)">RESUMEN ${w.year}</div>
        <ul class="summary-list">
          <li><span>Libros leídos</span><strong>${s.total_unique_books}</strong></li>
          <li><span>Páginas totales</span><strong>${formatNumber(s.total_pages)}</strong></li>
          <li><span>Género #1</span><strong>${escapeHtml(topGenre ? topGenre.name : "—")}</strong></li>
          <li><span>Autores (nuevos / rep.)</span><strong>${a.total_distinct} (${a.new_count} / ${a.returning_count})</strong></li>
          <li><span>Sagas (emp. / term.)</span><strong>${sr.total_touched} (${sr.started_count} / ${sr.finished_count})</strong></li>
          <li><span>Tono dominante</span><strong>${escapeHtml(topTone)}</strong></li>
        </ul>
      </div>
      <div style="display:flex;flex-direction:column;gap:12px">
        <button id="btn-download-png" class="action-btn" type="button">📸 Descargar Tarjeta PNG</button>
        <button id="btn-go-explorer" class="action-btn secondary" type="button">🔎 Ver todos los libros en Explorador</button>
      </div>
    </div>
  `;

  return [slide1, slide2, slide3, slide4, slide5, slide6, slide7, slide8];
}

function goSlide(delta) {
  const next = state.slideIndex + delta;
  if (next < 0 || next >= state.totalSlides) return;
  state.slideIndex = next;
  renderStories();
}

function renderStories() {
  const w = state.wrapped;
  const slides = buildSlides(w);
  state.totalSlides = slides.length;
  state.slideIndex = Math.max(0, Math.min(state.slideIndex, slides.length - 1));

  document.body.setAttribute("data-theme", String(state.slideIndex % 8));

  el("story-progress").innerHTML = slides
    .map((_, idx) => {
      const cls = idx === state.slideIndex ? "active" : idx < state.slideIndex ? "done" : "";
      return `<button class="progress-seg ${cls}" data-slide="${idx}" type="button" aria-label="Ir al capítulo ${idx + 1}"></button>`;
    })
    .join("");

  el("slide-container").innerHTML = slides[state.slideIndex];
  el("slide-counter").textContent = `${state.slideIndex + 1} / ${slides.length}`;
  el("prev-slide").disabled = state.slideIndex === 0;
  el("next-slide").disabled = state.slideIndex === slides.length - 1;
  el("mobile-prev").disabled = state.slideIndex === 0;
  el("mobile-next").disabled = state.slideIndex === slides.length - 1;

  document.querySelectorAll(".progress-seg").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.slideIndex = Number(btn.dataset.slide);
      renderStories();
    });
  });

  const pngBtn = el("btn-download-png");
  if (pngBtn) pngBtn.addEventListener("click", downloadSummaryCardPng);
  const expBtn = el("btn-go-explorer");
  if (expBtn) expBtn.addEventListener("click", () => switchMode("explorer"));
}

function fitCanvasText(ctx, text, maxWidth, startPx, weight = "800") {
  let size = startPx;
  while (size > 24) {
    ctx.font = `${weight} ${size}px sans-serif`;
    if (ctx.measureText(text).width <= maxWidth) break;
    size -= 2;
  }
  return ctx.font;
}

function downloadSummaryCardPng() {
  const w = state.wrapped;
  const canvas = el("share-canvas");
  const ctx = canvas.getContext("2d");
  const width = canvas.width;
  const height = canvas.height;

  const grad = ctx.createLinearGradient(0, 0, width, height);
  grad.addColorStop(0, "#090d16");
  grad.addColorStop(0.55, "#113b2b");
  grad.addColorStop(1, "#2a1647");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, width, height);

  ctx.fillStyle = "#1ed760";
  ctx.font = "900 54px sans-serif";
  ctx.fillText(`BOOK WRAPPED ${w.year}`, 88, 160);

  ctx.fillStyle = "rgba(255,255,255,0.72)";
  ctx.font = "500 32px sans-serif";
  ctx.fillText("Resumen lector de tu año en Notion", 88, 215);

  const rows = [
    ["Libros leídos", `${w.summary.total_unique_books}`],
    ["Páginas totales", formatNumber(w.summary.total_pages)],
    ["Género #1", w.genres.top_genre ? `${w.genres.top_genre.name} (${w.genres.top_genre.count})` : "—"],
    ["Autores leídos", `${w.authors.total_distinct} (${w.authors.new_count} nuevos · ${w.authors.returning_count} rep.)`],
    ["Sagas", `${w.series.total_touched} (${w.series.started_count} emp. · ${w.series.finished_count} term.)`],
    ["Tono dominante", w.dna.tones?.[0]?.name || "—"],
    ["Valoración media", w.summary.avg_rating ? `${w.summary.avg_rating} / 5` : "—"]
  ];

  let y = 340;
  rows.forEach(([label, val]) => {
    ctx.fillStyle = "rgba(255,255,255,0.08)";
    ctx.fillRect(80, y - 55, width - 160, 145);
    ctx.fillStyle = "rgba(248,250,252,0.72)";
    ctx.font = "600 30px sans-serif";
    ctx.fillText(label, 115, y);
    ctx.fillStyle = "#ffd166";
    fitCanvasText(ctx, val, width - 230, 44, "800");
    ctx.fillText(val, 115, y + 58);
    y += 175;
  });

  ctx.fillStyle = "rgba(255,255,255,0.5)";
  ctx.font = "500 26px sans-serif";
  ctx.fillText("Generado con Book Wrapped", 88, height - 90);

  const filename = `book_wrapped_${w.year}.png`;
  canvas.toBlob((blob) => {
    if (!blob) return;
    if (state.lastPngUrl) URL.revokeObjectURL(state.lastPngUrl);
    const blobUrl = URL.createObjectURL(blob);
    state.lastPngUrl = blobUrl;
    state.lastPngFile = new File([blob], filename, { type: "image/png" });

    const previewImg = el("png-preview-img");
    previewImg.src = blobUrl;

    const dlLink = el("btn-download-png-link");
    dlLink.href = blobUrl;
    dlLink.download = filename;

    const shareBtn = el("btn-share-png");
    const canNativeShare = Boolean(
      navigator.canShare && navigator.canShare({ files: [state.lastPngFile] })
    );
    shareBtn.classList.toggle("hidden", !canNativeShare);

    el("png-modal").classList.remove("hidden");

    // En escritorio (donde no hay hoja de compartir nativa), lanza también la descarga directa
    if (!canNativeShare) {
      dlLink.click();
    }
  }, "image/png");
}

function renderExplorer() {
  const w = state.wrapped;
  const query = el("search-input").value.trim().toLowerCase();
  const genreFilter = el("filter-genre").value;
  const authorType = el("filter-author-type").value;
  const onlyFav = el("filter-fav").checked;

  const content = el("explorer-content");

  if (state.explorerTab === "books") {
    const allowedAuthors = authorType === "new"
      ? new Set(w.authors.new.map((a) => a.name))
      : authorType === "returning"
        ? new Set(w.authors.returning.map((a) => a.name))
        : null;

    const filtered = (w.books || []).filter((b) => {
      if (onlyFav && !b.favorite) return false;
      if (genreFilter && !(b.genres || []).includes(genreFilter)) return false;
      if (allowedAuthors && !(b.authors || []).some((au) => allowedAuthors.has(au))) return false;
      if (query) {
        const hay = [b.title, ...(b.authors || []), ...(b.genres || []), ...(b.series || [])]
          .join(" ")
          .toLowerCase();
        if (!hay.includes(query)) return false;
      }
      return true;
    });

    content.innerHTML = filtered.length
      ? `<div class="books-grid">${filtered.map((b) => `
          <div class="book-card">
            ${renderBookCover(b)}
            <div class="book-info">
              <div class="book-title">${escapeHtml(b.title)}</div>
              <div class="book-sub">${escapeHtml((b.authors || []).join(", ") || "Sin autor")}</div>
              <div class="book-sub">${escapeHtml(b.read_date || "")}${b.pages ? ` · ${b.pages} págs` : ""}</div>
              <div class="book-sub">${escapeHtml(b.rating_raw || "")}${b.favorite ? " · ★ Favorito" : ""}</div>
              <div class="swatch-row" style="margin-top:4px">
                ${(b.genres || []).map((gn) => `<span class="pill">${escapeHtml(gn)}</span>`).join("")}
                ${(b.series || []).map((sr) => `<span class="pill finished">${escapeHtml(sr)}${b.saga_number ? ` #${b.saga_number}` : ""}</span>`).join("")}
              </div>
            </div>
          </div>`).join("")}</div>`
      : `<div class="state-card">No hay libros que coincidan con los filtros actuales.</div>`;
    return;
  }

  if (state.explorerTab === "authors") {
    const filtered = (w.authors.all || []).filter((a) => {
      if (authorType === "new" && !a.is_new) return false;
      if (authorType === "returning" && !a.is_returning) return false;
      if (query && !a.name.toLowerCase().includes(query) && !a.titles_in_year.join(" ").toLowerCase().includes(query)) {
        return false;
      }
      return true;
    });
    content.innerHTML = `<div class="author-grid">${filtered.map((a) => `
      <div class="author-card" style="align-items:flex-start">
        <div class="avatar">${a.avatar_url ? `<img src="${escapeHtml(a.avatar_url)}" alt="${escapeHtml(a.name)}" onerror="this.remove()" />` : escapeHtml(initials(a.name))}</div>
        <div>
          <div style="font-weight:800">${escapeHtml(a.name)}</div>
          <div class="rank-meta">${a.books_in_year} libro(s) en ${w.year} · ${formatNumber(a.pages_in_year)} págs</div>
          <div style="margin:6px 0;display:flex;gap:6px;flex-wrap:wrap">
            <span class="pill ${a.is_new ? "new" : "returning"}">${a.is_new ? "Nuevo" : `Repetido (${a.previous_books_count} antes)`}</span>
            ${a.is_multi_in_year ? `<span class="pill finished">Múltiple en ${w.year}</span>` : ""}
          </div>
          <div class="book-sub">${a.titles_in_year.map(escapeHtml).join(" · ")}</div>
        </div>
      </div>`).join("")}</div>`;
    return;
  }

  if (state.explorerTab === "series") {
    const filtered = (w.series.all || []).filter((s) =>
      !query || s.name.toLowerCase().includes(query) || s.titles_read_in_year.join(" ").toLowerCase().includes(query)
    );
    content.innerHTML = `<div class="series-grid">${filtered.map((s) => `
      <div class="series-card">
        <div class="rank-head">
          <span>${escapeHtml(s.name)}</span>
          <span class="pill ${s.finished_in_year ? "finished" : "new"}">${escapeHtml(s.lifecycle)}</span>
        </div>
        <div class="rank-meta">${s.read_up_to_year_count} de ${s.total_books} libros (${s.progress_pct}%)</div>
        <div class="bar-track"><div class="bar-fill" style="width:${s.progress_pct}%"></div></div>
        <div class="book-sub">En ${w.year}: ${s.titles_read_in_year.map(escapeHtml).join(" · ")}</div>
      </div>`).join("") || `<div class="state-card">No hay sagas registradas en ${w.year}.</div>`}</div>`;
    return;
  }

  if (state.explorerTab === "genres") {
    const filtered = (w.genres.breakdown || []).filter((g) => !query || g.name.toLowerCase().includes(query));
    content.innerHTML = `<div class="rank-list">${filtered.map((g, i) => `
      <div class="rank-item">
        <div class="rank-head">
          <span>#${i + 1} · ${escapeHtml(g.name)}</span>
          <span class="rank-meta">${g.count} libros (${g.percentage}%) · ${formatNumber(g.pages)} págs</span>
        </div>
        <div class="book-sub" style="margin-top:6px">${g.books.map(escapeHtml).join(" · ")}</div>
      </div>`).join("")}</div>`;
  }
}

function switchMode(mode) {
  state.mode = mode;
  el("btn-mode-stories").classList.toggle("active", mode === "stories");
  el("btn-mode-explorer").classList.toggle("active", mode === "explorer");
  el("stories-view").classList.toggle("hidden", mode !== "stories");
  el("explorer-view").classList.toggle("hidden", mode !== "explorer");
  if (mode === "stories") renderStories();
  else renderExplorer();
}

function showWrapped(wrapped) {
  state.wrapped = wrapped;
  state.slideIndex = 0;
  el("loading-view").classList.add("hidden");
  el("error-view").classList.add("hidden");
  setStatusText(wrapped);
  populateControls(wrapped);
  switchMode(state.mode);
}

async function fetchWrapped(year = null) {
  if (state.isStandalone) {
    showWrapped(window.__EMBEDDED_WRAPPED__);
    return;
  }
  el("loading-view").classList.remove("hidden");
  el("error-view").classList.add("hidden");
  el("stories-view").classList.add("hidden");
  el("explorer-view").classList.add("hidden");

  try {
    const qs = year ? `?year=${encodeURIComponent(year)}` : "";
    const res = await fetch(`/api/wrapped${qs}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Error cargando datos");
    showWrapped(data);
  } catch (err) {
    el("loading-view").classList.add("hidden");
    el("error-view").classList.remove("hidden");
    el("error-message").textContent = err.message;
  }
}

async function triggerSync() {
  if (state.isStandalone) return;
  const btn = el("btn-sync");
  btn.disabled = true;
  btn.textContent = "Sincronizando...";
  try {
    const year = el("year-select").value;
    const qs = year ? `?year=${encodeURIComponent(year)}` : "";
    const res = await fetch(`/api/sync${qs}`, { method: "POST" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Error al sincronizar con Notion");
    showWrapped(data);
  } catch (err) {
    alert(`Error sincronizando: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = "↻ Sincronizar";
  }
}

function wireEvents() {
  el("btn-mode-stories").addEventListener("click", () => switchMode("stories"));
  el("btn-mode-explorer").addEventListener("click", () => switchMode("explorer"));
  el("year-select").addEventListener("change", (e) => fetchWrapped(e.target.value));
  el("btn-sync").addEventListener("click", triggerSync);
  el("btn-retry").addEventListener("click", () => fetchWrapped());
  el("btn-export").addEventListener("click", () => {
    const year = el("year-select").value;
    window.location.href = `/api/export?year=${encodeURIComponent(year)}`;
  });

  el("prev-slide").addEventListener("click", () => goSlide(-1));
  el("next-slide").addEventListener("click", () => goSlide(1));
  el("mobile-prev").addEventListener("click", () => goSlide(-1));
  el("mobile-next").addEventListener("click", () => goSlide(1));

  // Gestos táctiles (swipe horizontal en móvil)
  let touchStartX = 0;
  let touchStartY = 0;
  const stage = el("slide-container");
  stage.addEventListener("touchstart", (e) => {
    const t = e.changedTouches[0];
    touchStartX = t.clientX;
    touchStartY = t.clientY;
  }, { passive: true });
  stage.addEventListener("touchend", (e) => {
    const t = e.changedTouches[0];
    const dx = t.clientX - touchStartX;
    const dy = t.clientY - touchStartY;
    if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.2) {
      goSlide(dx < 0 ? 1 : -1);
    }
  }, { passive: true });

  document.addEventListener("keydown", (e) => {
    if (state.mode !== "stories") return;
    if (["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement?.tagName)) return;
    if (e.key === "ArrowRight" || e.key === " ") {
      e.preventDefault();
      goSlide(1);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      goSlide(-1);
    }
  });

  ["search-input", "filter-genre", "filter-author-type", "filter-fav"].forEach((id) => {
    el(id).addEventListener("input", renderExplorer);
    el(id).addEventListener("change", renderExplorer);
  });

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.explorerTab = btn.dataset.tab;
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b === btn));
      renderExplorer();
    });
  });

  const pngModal = el("png-modal");
  el("btn-close-png-modal").addEventListener("click", () => pngModal.classList.add("hidden"));
  pngModal.addEventListener("click", (e) => {
    if (e.target === pngModal) pngModal.classList.add("hidden");
  });
  el("btn-share-png").addEventListener("click", async () => {
    if (!state.lastPngFile || !navigator.share) return;
    try {
      await navigator.share({
        files: [state.lastPngFile],
        title: `Book Wrapped ${state.wrapped?.year || ""}`.trim()
      });
    } catch (err) {
      if (err && err.name !== "AbortError") {
        alert("Mantén pulsada la imagen de arriba para guardarla en Fotos.");
      }
    }
  });
}

wireEvents();
fetchWrapped();
