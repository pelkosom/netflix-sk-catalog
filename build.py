#!/usr/bin/env python3
"""Netflix Slovakia CSFD Catalog — interactive mobile-friendly viewer."""
import json
from pathlib import Path

data = json.loads(Path('data.json').read_text())

html = """<!DOCTYPE html>
<html lang="sk">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Netflix Katalóg — CSFD Rating ≥75%</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #0f0f0f; color: #e0e0e0; }
    .container { max-width: 1200px; margin: 0 auto; padding: 1rem; }
    header { margin-bottom: 2rem; }
    h1 { font-size: 1.8rem; margin-bottom: 0.5rem; color: #fff; }
    .stats { display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 1.5rem; }
    .stat { background: #1a1a1a; padding: 1rem; border-radius: 8px; border-left: 3px solid #e50914; }
    .stat-val { font-size: 1.5rem; font-weight: bold; color: #e50914; }
    .stat-label { font-size: 0.85rem; color: #999; margin-top: 0.25rem; }
    
    .controls { margin-bottom: 1.5rem; display: flex; gap: 0.5rem; flex-wrap: wrap; }
    input, select { background: #1a1a1a; color: #e0e0e0; border: 1px solid #333; padding: 0.5rem; border-radius: 4px; }
    input::placeholder { color: #666; }
    button { background: #e50914; color: white; border: none; padding: 0.5rem 1rem; border-radius: 4px; cursor: pointer; font-weight: 600; }
    button:hover { background: #c40812; }
    
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 1rem; }
    .card { background: #1a1a1a; border: 1px solid #333; border-radius: 8px; overflow: hidden; transition: transform 0.2s, border-color 0.2s; cursor: pointer; }
    .card:hover { transform: translateY(-4px); border-color: #e50914; }
    
    .card-rating { position: absolute; top: 0.5rem; right: 0.5rem; background: #e50914; color: white; padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.85rem; font-weight: bold; }
    .card-poster { position: relative; width: 100%; height: 160px; background: linear-gradient(135deg, #333, #1a1a1a); display: flex; align-items: center; justify-content: center; }
    .card-content { padding: 1rem; }
    .card-title { font-weight: 600; margin-bottom: 0.5rem; font-size: 1rem; }
    .card-meta { font-size: 0.85rem; color: #999; margin-bottom: 0.5rem; }
    .card-genres { display: flex; flex-wrap: wrap; gap: 0.5rem; }
    .tag { background: #333; padding: 0.25rem 0.5rem; border-radius: 3px; font-size: 0.75rem; }
    .card-url { margin-top: 0.75rem; padding-top: 0.75rem; border-top: 1px solid #333; }
    .card-url a { color: #e50914; text-decoration: none; font-size: 0.85rem; }
    .card-url a:hover { text-decoration: underline; }
    
    .search-active { display: none; }
    @media (max-width: 768px) {
      .grid { grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); }
      h1 { font-size: 1.4rem; }
      .stats { flex-direction: column; }
    }
    
    .filter-group { background: #1a1a1a; padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; }
    .filter-group label { display: block; margin-bottom: 0.5rem; font-size: 0.9rem; }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>🎬 Netflix Slovakia Katalóg</h1>
      <p style="color: #999;">""" + str(len(data)) + """ seriálov s CSFD ratingom ≥75%</p>
    </header>
    
    <div class="stats">
      <div class="stat">
        <div class="stat-val">""" + str(len(data)) + """</div>
        <div class="stat-label">Seriálov</div>
      </div>
      <div class="stat">
        <div class="stat-val">""" + str(min(r['rating'] for r in data)) + """–""" + str(max(r['rating'] for r in data)) + """%</div>
        <div class="stat-label">Rating rozsah</div>
      </div>
      <div class="stat">
        <div class="stat-val">""" + str(len(set(g for r in data for g in r['genres']))) + """</div>
        <div class="stat-label">Žánrov</div>
      </div>
    </div>
    
    <div class="filter-group">
      <input type="text" id="search" placeholder="Hľadaj názov..." style="width: 100%; margin-bottom: 0.5rem;">
      <label>Minimálny rating: <input type="range" id="minRating" min="75" max="100" value="75" style="width: 100%;"></label>
      <span id="ratingVal">75%</span>
      <select id="genreFilter" style="width: 100%; margin-top: 0.5rem;">
        <option value="">Všetky žánre</option>
      </select>
    </div>
    
    <div class="grid" id="grid"></div>
  </div>
  
  <script>
    const data = """ + json.dumps(data) + """;
    const grid = document.getElementById('grid');
    const search = document.getElementById('search');
    const minRating = document.getElementById('minRating');
    const genreFilter = document.getElementById('genreFilter');
    const ratingVal = document.getElementById('ratingVal');
    
    // Populate genres
    const genres = new Set();
    data.forEach(item => item.genres.forEach(g => genres.add(g)));
    [...genres].sort().forEach(g => {
      const opt = document.createElement('option');
      opt.value = g;
      opt.textContent = g;
      genreFilter.appendChild(opt);
    });
    
    function render() {
      const q = search.value.toLowerCase();
      const minR = parseInt(minRating.value);
      const genre = genreFilter.value;
      
      const filtered = data.filter(item => {
        const matchSearch = item.title.toLowerCase().includes(q) || item.genres.some(g => g.toLowerCase().includes(q));
        const matchRating = item.rating >= minR;
        const matchGenre = !genre || item.genres.includes(genre);
        return matchSearch && matchRating && matchGenre;
      }).sort((a,b) => b.rating - a.rating);
      
      grid.innerHTML = filtered.map(item => `
        <div class="card">
          <div class="card-poster">
            <div class="card-rating">${item.rating}%</div>
            🎬
          </div>
          <div class="card-content">
            <div class="card-title">${item.title}</div>
            <div class="card-meta">${item.year} • ${item.type}</div>
            <div class="card-genres">
              ${item.genres.map(g => `<span class="tag">${g}</span>`).join('')}
            </div>
            <div class="card-url">
              <a href="${item.url}" target="_blank">Otvoriť na Netflix →</a>
            </div>
          </div>
        </div>
      `).join('');
    }
    
    search.addEventListener('input', render);
    minRating.addEventListener('input', e => {
      ratingVal.textContent = e.target.value + '%';
      render();
    });
    genreFilter.addEventListener('change', render);
    
    render();
  </script>
</body>
</html>"""

Path('index.html').write_text(html)
print('✓ index.html vytvorený')
