/**
 * ENCODERS — Candidate Ranking Dashboard
 * Core Interactions & Data Rendering
 */

document.addEventListener('DOMContentLoaded', () => {
    // ── Number Animations ──
    const animateValue = (obj, start, end, duration, isFloat = false) => {
        let startTimestamp = null;
        const step = (timestamp) => {
            if (!startTimestamp) startTimestamp = timestamp;
            const progress = Math.min((timestamp - startTimestamp) / duration, 1);
            // ease out cubic
            const easeOut = 1 - Math.pow(1 - progress, 3);
            const current = progress === 1 ? end : start + (end - start) * easeOut;
            
            if (isFloat) {
                obj.innerHTML = current.toFixed(4);
            } else {
                obj.innerHTML = Math.floor(current).toLocaleString();
            }
            
            if (progress < 1) {
                window.requestAnimationFrame(step);
            } else {
                const suffix = obj.getAttribute('data-suffix');
                if(suffix) obj.innerHTML += suffix;
            }
        };
        window.requestAnimationFrame(step);
    };

    // Trigger animations when stats come into view
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
                
                // Animate numbers inside
                const nums = entry.target.querySelectorAll('[data-target]');
                nums.forEach(num => {
                    if (num.dataset.animated) return;
                    num.dataset.animated = 'true';
                    const target = parseFloat(num.getAttribute('data-target'));
                    animateValue(num, 0, target, 2000, target % 1 !== 0);
                });
                
                // Animate the single score value which is hardcoded for style
                const scoreVal = entry.target.querySelector('.score-val');
                if (scoreVal && !scoreVal.dataset.animated) {
                    scoreVal.dataset.animated = 'true';
                    animateValue(scoreVal, 0, 0.9074, 2000, true);
                }
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll('.stat-card, .hero-stats-strip, .method-card, .arch-node').forEach(el => {
        observer.observe(el);
        if(!el.classList.contains('hero-stats-strip')) {
            el.classList.add('fade-up');
        }
    });

    // ── Navbar Scroll ──
    const navbar = document.getElementById('navbar');
    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            navbar.style.background = 'rgba(8,9,13,0.95)';
            navbar.style.borderBottom = '1px solid var(--border-lit)';
        } else {
            navbar.style.background = 'rgba(8,9,13,0.72)';
            navbar.style.borderBottom = '1px solid var(--border)';
        }
    });

    // ── Data Rendering ──
    const tableBody = document.getElementById('rankBody');
    const searchInput = document.getElementById('searchInput');
    const tabs = document.querySelectorAll('.tab');
    let currentLimit = 10;
    
    // Extracted from Python script global variable candidatesData
    let data = typeof candidatesData !== 'undefined' ? candidatesData : [];

    const renderTable = (limit, filter = '') => {
        tableBody.innerHTML = '';
        
        let filtered = data;
        if (filter) {
            const q = filter.toLowerCase();
            filtered = data.filter(c => {
                return c.candidate_id.toLowerCase().includes(q) || 
                       c.reasoning.toLowerCase().includes(q) ||
                       c.rank.includes(q);
            });
        }
        
        const toShow = filtered.slice(0, limit);
        
        if (toShow.length === 0) {
            tableBody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:3rem; color:var(--text-muted)">No candidates found matching your search.</td></tr>';
            return;
        }

        toShow.forEach((c, idx) => {
            const rank = parseInt(c.rank);
            const score = parseFloat(c.score);
            const percent = score * 100;
            
            let scoreClass = 'mid';
            if (score >= 0.88) scoreClass = 'high';
            else if (score < 0.83) scoreClass = 'low';
            
            let rankClass = rank <= 3 ? 'top3' : '';
            
            const tr = document.createElement('tr');
            tr.onclick = () => openModal(c);
            
            // Extract some tags from reasoning
            const reason = c.reasoning;
            
            tr.innerHTML = `
                <td class="col-rank"><span class="rank-num ${rankClass}">#${rank}</span></td>
                <td class="col-id"><span class="cand-id">${c.candidate_id}</span></td>
                <td class="col-score"><span class="score-cell ${scoreClass}">${score.toFixed(4)}</span></td>
                <td class="col-bar">
                    <div class="score-bar-wrapper">
                        <div class="score-bar-fill" style="width: 0%;" data-width="${percent}%"></div>
                    </div>
                </td>
                <td class="col-company">${c.company || '---'}</td>
                <td class="col-exp">${c.experience || '---'}</td>
                <td class="col-skills"><div style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;width:150px;" title="${c.skills || ''}">${c.skills || '---'}</div></td>
                <td class="col-reason"><div class="reason-text">${reason}</div></td>
            `;
            tableBody.appendChild(tr);
        });

        // Trigger bar animations
        setTimeout(() => {
            document.querySelectorAll('.score-bar-fill').forEach(bar => {
                bar.style.width = bar.getAttribute('data-width');
            });
        }, 50);
    };

    // Initial render
    renderTable(currentLimit);

    // Tab clicks
    tabs.forEach(tab => {
        tab.addEventListener('click', (e) => {
            tabs.forEach(t => t.classList.remove('active'));
            e.target.classList.add('active');
            currentLimit = parseInt(e.target.getAttribute('data-range'));
            renderTable(currentLimit, searchInput.value);
        });
    });

    // Search input
    searchInput.addEventListener('input', (e) => {
        renderTable(currentLimit, e.target.value);
    });


    // ── Modal Handling ──
    const modal = document.getElementById('candidateModal');
    const closeBtn = document.getElementById('modalClose');
    
    const openModal = (c) => {
        const score = parseFloat(c.score);
        document.getElementById('modalRank').innerText = '#' + c.rank;
        document.getElementById('modalScoreVal').innerText = score.toFixed(4);
        
        // Extract title and company from reasoning (heuristic for demo)
        const reason = c.reasoning;
        const titleMatch = reason.match(/^([^w]+) with/);
        const compMatch = reason.match(/at ([^;]+);/);
        
        document.getElementById('modalTitle').innerText = titleMatch ? titleMatch[1].trim() : 'AI Engineer';
        document.getElementById('modalCompany').innerText = compMatch ? '@ ' + compMatch[1].trim() : '';
        
        document.getElementById('modalReasoning').innerText = reason;
        
        // Generate some fake tags based on reasoning text to look nice
        const tagContainer = document.getElementById('modalTags');
        tagContainer.innerHTML = '';
        
        const possibleTags = ['Weaviate', 'Pinecone', 'OpenSearch', 'Elasticsearch', 'Qdrant', 'Milvus', 'FAISS', 'LoRA', 'QLoRA', 'PEFT', 'Information Retrieval', 'Learning to Rank', 'Vector Search', 'Python'];
        
        possibleTags.forEach(t => {
            if (reason.toLowerCase().includes(t.toLowerCase())) {
                const span = document.createElement('span');
                span.className = 'modal-tag';
                span.innerText = t;
                tagContainer.appendChild(span);
            }
        });
        
        // Animate ring
        const ring = document.getElementById('modalRing');
        ring.style.strokeDashoffset = '264'; // reset
        
        modal.classList.add('open');
        document.body.style.overflow = 'hidden';
        
        setTimeout(() => {
            const percent = score * 100;
            const offset = 264 - (percent / 100) * 264;
            ring.style.strokeDashoffset = offset;
        }, 100);
    };

    closeBtn.addEventListener('click', () => {
        modal.classList.remove('open');
        document.body.style.overflow = '';
    });

    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('open');
            document.body.style.overflow = '';
        }
    });

    // Esc key close
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && modal.classList.contains('open')) {
            modal.classList.remove('open');
            document.body.style.overflow = '';
        }
    });

    // ── File Upload Handling ──
    const fileUpload = document.getElementById('fileUpload');
    const uploadStatus = document.getElementById('uploadStatus');

    if (fileUpload) {
        fileUpload.addEventListener('change', async (e) => {
            const file = e.target.files[0];
            if (!file) return;

            uploadStatus.className = 'upload-status loading';
            uploadStatus.innerText = `Uploading and ranking ${file.name}... this takes ~30s for 100K candidates.`;

            const formData = new FormData();
            formData.append('file', file);

            try {
                const response = await fetch('/api/rank', {
                    method: 'POST',
                    body: formData
                });

                if (!response.ok) {
                    throw new Error(`Server returned ${response.status}`);
                }

                const result = await response.json();
                
                // Update data globally
                data = result.results;
                
                // Update stats
                const m = result.metrics;
                document.getElementById('statCandidates').innerText = m.candidates_scored.toLocaleString();
                document.getElementById('statRuntime').innerText = m.runtime_sec + 's';
                document.getElementById('statHoneypots').innerText = m.honeypots_caught;
                
                // Re-render
                renderTable(currentLimit, searchInput.value);
                
                uploadStatus.className = 'upload-status success';
                uploadStatus.innerText = `✅ Success! Scored ${m.candidates_scored} candidates in ${m.runtime_sec}s.`;
                
                // Scroll to results
                document.getElementById('rankings').scrollIntoView({ behavior: 'smooth' });

            } catch (err) {
                console.error(err);
                uploadStatus.className = 'upload-status error';
                uploadStatus.innerText = `❌ Error: ${err.message}`;
            }
            
            // Reset input
            fileUpload.value = '';
        });
    }
});
