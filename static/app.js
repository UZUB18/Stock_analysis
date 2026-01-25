// Application State
        const state = {
            currentTicker: null,
            analysisData: null,
            selectedAgent: 'synthesizer',
            chatHistory: [],
            isAnalyzing: false,
            analysisMode: 'deep'
        };

        // DOM Elements
        const tickerForm = document.getElementById('tickerForm');
        const tickerInput = document.getElementById('tickerInput');
        const tickerDisplay = document.getElementById('tickerDisplay');
        const chatContainer = document.getElementById('chatContainer');
        const progressBar = document.getElementById('progressBar');
        const drawerOverlay = document.getElementById('drawerOverlay');
        const leftSidebar = document.getElementById('leftSidebar');
        const rightSidebar = document.getElementById('rightSidebar');
        const agentLog = document.getElementById('agentLog');
        const agentScopeModal = document.getElementById('agentScopeModal');
        const agentScopeTitle = document.getElementById('agentScopeTitle');
        const agentScopeSubtitle = document.getElementById('agentScopeSubtitle');
        const agentScopeBody = document.getElementById('agentScopeBody');
        let agentScopeTimer = null;
        const heroSpinner = document.getElementById('heroSpinner');
        const heroLoadingText = document.getElementById('heroLoadingText');
        const qualitativeDimensionsEl = document.getElementById('qualitativeDimensions');
        const qualitativeUnfairAdvantageEl = document.getElementById('qualitativeUnfairAdvantage');
        const ruleOf40SummaryEl = document.getElementById('ruleOf40Summary');
        const heroStatusEl = document.getElementById('heroStatus');
        let heroTimelineTimer = null;

        // Agent colors for status
        const agentColors = {
            orchestrator: '#6B8E6B',
            gatherer: '#D6AD60',
            accountant: '#3B82F6',
            detective: '#06B6D4',
            skeptic: '#D97757',
            synthesizer: '#6B8E6B'
        };

        const agentLineMap = {
            gatherer: 'line-orchestrator-gatherer',
            accountant: 'line-orchestrator-accountant',
            detective: 'line-orchestrator-detective',
            skeptic: 'line-orchestrator-skeptic',
            synthesizer: 'line-orchestrator-synthesizer'
        };

        const agentScopeData = {
            orchestrator: {
                title: 'Orchestrator Core',
                subtitle: 'Command & Coordination',
                body: 'Directs the multi-agent workflow, assigns tasks, reconciles conflicting signals, and keeps the analysis on-time and aligned with the selected depth.'
            },
            gatherer: {
                title: 'Gatherer',
                subtitle: 'Market & Filings Intake',
                body: 'Collects filings, earnings transcripts, market news, and peer benchmarks to build the evidence base for the rest of the team.'
            },
            accountant: {
                title: 'Accountant',
                subtitle: 'Financial Diagnostics',
                body: 'Normalizes financial statements, computes ratios and cash-flow integrity checks, and surfaces efficiency and durability metrics.'
            },
            detective: {
                title: 'Detective',
                subtitle: 'Signals & Anomalies',
                body: 'Hunts for unusual shifts, competitive signals, and operational anomalies to explain performance inflections.'
            },
            skeptic: {
                title: "Skeptic",
                subtitle: 'Risk & Bear Case',
                body: 'Stress-tests assumptions, enumerates downside scenarios, and flags evidence that could invalidate the base thesis.'
            },
            synthesizer: {
                title: 'Synthesizer',
                subtitle: 'Narrative & Thesis',
                body: 'Compiles the consensus memo, aligns the evidence with the recommendation, and crafts the executive summary.'
            }
        };

        // Initialize
        document.addEventListener('DOMContentLoaded', () => {
            tickerForm.addEventListener('submit', handleTickerSubmit);
            document.getElementById('followUpForm').addEventListener('submit', handleFollowUpSubmit);
            document.getElementById('historyBtn').addEventListener('click', openHistoryModal);
            document.querySelectorAll('.agent-menu-item').forEach((btn) => {
                btn.addEventListener('click', () => openAgentScope(btn.dataset.agent));
            });

            // Mobile drawers
            document.getElementById('openLeftSidebar')?.addEventListener('click', () => openDrawer('left'));
            document.getElementById('openRightSidebar')?.addEventListener('click', () => openDrawer('right'));
            drawerOverlay?.addEventListener('click', closeDrawers);

            // Defaults
            setAnalysisMode('deep');
            loadLastRun();

            // Escape to close overlays/modals
            document.addEventListener('keydown', (e) => {
                if (e.key !== 'Escape') return;
                closeFollowUpModal();
                closeReportModal();
                closeHistoryModal();
                closeDrawers();
                closeAgentScope();
            });
        });

        // Handle ticker form submission
        async function handleTickerSubmit(e) {
            e.preventDefault();
            const ticker = tickerInput.value.trim().toUpperCase();
            if (!ticker || state.isAnalyzing) return;
            await startAnalysis(ticker);
        }

        async function startAnalysis(ticker) {
            state.currentTicker = ticker;
            state.isAnalyzing = true;
            tickerDisplay.textContent = ticker;
            tickerInput.value = '';

            // Close mobile drawers for a clean focus state
            closeDrawers();

            // Mode pill
            const modePill = document.getElementById('modePill');
            if (modePill) {
                modePill.classList.remove('hidden');
                modePill.textContent = state.analysisMode === 'fast' ? 'FAST' : 'DEEP';
            }

            // Add user message to chat
            addChatMessage('user', `Analyze ${ticker} (${state.analysisMode.toUpperCase()} mode).`);

            // Add AI processing message
            addChatMessage('ai', `
                <div class="flex items-center gap-2 mb-2 text-primary">
                    <span class="material-symbols-outlined text-sm spin-slow">sync</span>
                    <span class="text-xs font-mono">Initializing 6 Agents...</span>
                </div>
                Understood. Deploying the analysis framework for <span class="text-gray-900 dark:text-white font-bold">${ticker}</span>. Stand by for consolidated intelligence.
            `);

            // Reset UI
            resetAnalysisUI();
            
            // Start analysis
            try {
                await runAnalysis(ticker);
            } catch (error) {
                addChatMessage('ai', `<span class="text-accent">Error during analysis:</span> ${error.message}`);
                state.isAnalyzing = false;
            }
        }

        // Reset UI for new analysis
        function resetAnalysisUI() {
            // Reset agent indicators
            document.querySelectorAll('[id^="agent-"]').forEach(el => {
                el.classList.remove('active');
            });
            document.querySelectorAll('.agent-line').forEach(line => line.classList.remove('active'));
            document.querySelectorAll('.agent-menu-item').forEach(item => item.classList.remove('agent-menu-active'));
            if (agentLog) {
                agentLog.innerHTML = '';
            }

            // Reset progress
            progressBar.style.width = '0%';

            // Reset panels
            document.getElementById('heroLoading').classList.remove('hidden');
            document.getElementById('heroContent').classList.add('hidden');
            document.getElementById('heroMetrics').classList.add('hidden');
            document.getElementById('heroPanel').classList.remove('sentiment-glow-bullish', 'sentiment-glow-bearish');
            if (heroSpinner) {
                heroSpinner.classList.add('animate-spin');
                heroSpinner.classList.remove('border-primary/40');
            }
            if (heroLoadingText) {
                heroLoadingText.textContent = 'Running analysis...';
            }
            if (heroStatusEl) {
                heroStatusEl.innerHTML = '';
                logHeroStatus('Initializing multi-agent workflow...');
                startHeroTimeline();
            }
            
            document.getElementById('globalSentiment').textContent = 'Analyzing...';
            document.getElementById('globalSentiment').className = 'text-primary font-serif italic text-lg font-medium';

            // Reset sentiment circle
            document.getElementById('sentimentCircle').style.strokeDashoffset = '283';
            document.getElementById('sentimentCircle').className = 'text-secondary transition-all duration-1000';
            document.getElementById('sentimentPercent').textContent = '--%';
            document.getElementById('sentimentLabel').textContent = 'Analyzing';
            document.getElementById('sentimentLabel').className = 'text-[10px] font-bold text-primary uppercase tracking-widest';

            // Reset metrics
            document.getElementById('healthBar').style.width = '0%';
            const ts = document.getElementById('dataTimestamp');
            if (ts) ts.textContent = '--';
            if (qualitativeDimensionsEl) qualitativeDimensionsEl.innerHTML = '';
            if (qualitativeUnfairAdvantageEl) {
                qualitativeUnfairAdvantageEl.classList.add('hidden');
                qualitativeUnfairAdvantageEl.textContent = '';
            }
            if (ruleOf40SummaryEl) ruleOf40SummaryEl.textContent = '';
        }

        // Mode toggle
        function setAnalysisMode(mode) {
            state.analysisMode = (mode === 'fast') ? 'fast' : 'deep';

            const fastBtn = document.getElementById('modeFastBtn');
            const deepBtn = document.getElementById('modeDeepBtn');

            const selected = 'px-3 py-0.5 bg-white dark:bg-gray-600 shadow-sm rounded-full text-gray-900 dark:text-white font-bold';
            const unselected = 'px-3 py-0.5 text-gray-500 cursor-pointer hover:text-gray-700 dark:hover:text-gray-300';

            if (fastBtn && deepBtn) {
                if (state.analysisMode === 'fast') {
                    fastBtn.className = selected;
                    deepBtn.className = unselected;
                } else {
                    deepBtn.className = selected;
                    fastBtn.className = unselected;
                }
            }

            const modePill = document.getElementById('modePill');
            if (modePill && state.currentTicker) {
                modePill.classList.remove('hidden');
                modePill.textContent = state.analysisMode === 'fast' ? 'FAST' : 'DEEP';
            }
        }

        // Mobile drawers
        function openDrawer(which) {
            if (!drawerOverlay || !leftSidebar || !rightSidebar) return;
            drawerOverlay.classList.remove('hidden');

            if (which === 'left') {
                leftSidebar.classList.remove('-translate-x-[120%]');
                leftSidebar.classList.add('translate-x-0');
            } else {
                rightSidebar.classList.remove('translate-x-[120%]');
                rightSidebar.classList.add('translate-x-0');
            }
        }

        function closeDrawers() {
            if (!drawerOverlay || !leftSidebar || !rightSidebar) return;
            drawerOverlay.classList.add('hidden');

            // Only affects mobile (lg:* keeps the desktop layout intact)
            leftSidebar.classList.add('-translate-x-[120%]');
            leftSidebar.classList.remove('translate-x-0');

            rightSidebar.classList.add('translate-x-[120%]');
            rightSidebar.classList.remove('translate-x-0');
        }

        // Run the analysis
        async function runAnalysis(ticker) {
            const eventSource = new EventSource(`/api/analyze/${ticker}?mode=${encodeURIComponent(state.analysisMode)}`);
            
            eventSource.onmessage = (event) => {
                const data = JSON.parse(event.data);
                handleAgentUpdate(data);
            };

            eventSource.onerror = (error) => {
                console.error('SSE Error:', error);
                eventSource.close();
                state.isAnalyzing = false;
                stopHeroTimeline();
            };

            eventSource.addEventListener('complete', (event) => {
                const data = JSON.parse(event.data);
                handleAnalysisComplete(data);
                eventSource.close();
                state.isAnalyzing = false;
            });

            eventSource.addEventListener('error', (event) => {
                const data = JSON.parse(event.data);
                addChatMessage('ai', `<span class="text-accent">Analysis Error:</span> ${data.message}`);
                eventSource.close();
                state.isAnalyzing = false;
                stopHeroTimeline();
            });
        }

        // Handle individual agent updates
        function handleAgentUpdate(data) {
            const { agent, status, progress } = data;
            
            // Update agent network node
            const agentEl = document.getElementById(`agent-${agent}`);
            if (agentEl) {
                agentEl.classList.add('active');
                if (status === 'complete') {
                    setTimeout(() => agentEl.classList.remove('active'), 1200);
                }
            }

            setAgentMenuActive(agent, true);
            if (status === 'complete') {
                setTimeout(() => setAgentMenuActive(agent, false), 1200);
            }

            // Highlight connection lines from orchestrator
            const lineId = agentLineMap[agent];
            const lineEl = lineId ? document.getElementById(lineId) : null;
            if (lineEl) {
                lineEl.classList.add('active');
                if (status === 'complete') {
                    setTimeout(() => lineEl.classList.remove('active'), 1400);
                }
            }

            // Update progress bar
            progressBar.style.width = `${progress}%`;

            // Log ping
            logAgentPing(agent, status);
            if (agent) {
                const label = agent.charAt(0).toUpperCase() + agent.slice(1);
                const msg = status === 'complete'
                    ? `${label} agent completed its pass.`
                    : `${label} agent is running analysis...`;
                logHeroStatus(msg);
            }
        }

        function logAgentPing(agent, status) {
            if (!agentLog) return;
            const entry = document.createElement('div');
            const label = agent ? agent.toUpperCase() : 'AGENT';
            entry.innerHTML = `<span class="font-mono text-[10px] text-primary mr-2">${label}</span><span class="text-gray-300">${status === 'complete' ? 'completed' : 'active'}</span>`;
            agentLog.prepend(entry);
            while (agentLog.children.length > 6) {
                agentLog.removeChild(agentLog.lastChild);
            }
        }

        function logHeroStatus(message) {
            if (!heroStatusEl) return;
            const entry = document.createElement('div');
            entry.className = 'fade-rise';
            entry.textContent = message;
            heroStatusEl.prepend(entry);
            setTimeout(() => entry.classList.add('fade-out'), 3200);
            setTimeout(() => entry.remove(), 3800);
            while (heroStatusEl.children.length > 5) {
                heroStatusEl.removeChild(heroStatusEl.lastChild);
            }
        }

        function startHeroTimeline() {
            stopHeroTimeline();
            const steps = [
                'Booting orchestration layer...',
                'Parsing filings and market feeds...',
                'Normalizing financial statements...',
                'Computing forensic ratios...',
                'Scanning competitive signals...',
                'Stress-testing the bear case...',
                'Synthesizing investment thesis...',
                'Calibrating recommendation confidence...',
                'Packaging executive briefing...'
            ];
            let idx = 0;
            heroTimelineTimer = setInterval(() => {
                if (!state.isAnalyzing) {
                    stopHeroTimeline();
                    return;
                }
                if (idx < steps.length) {
                    logHeroStatus(steps[idx]);
                    idx += 1;
                } else {
                    logHeroStatus('Continuing deep-dive validation...');
                }
            }, 1800);
        }

        function stopHeroTimeline() {
            if (heroTimelineTimer) {
                clearInterval(heroTimelineTimer);
                heroTimelineTimer = null;
            }
        }

        function setAgentMenuActive(agent, active) {
            const btn = document.getElementById(`agent-menu-${agent}`);
            if (!btn) return;
            btn.classList.toggle('agent-menu-active', active);
        }

        function openAgentScope(agent) {
            if (!agentScopeModal) return;
            const data = agentScopeData[agent] || { title: 'Agent', subtitle: 'Scope', body: 'Scope details will appear here.' };
            if (agentScopeTitle) agentScopeTitle.textContent = data.title;
            if (agentScopeSubtitle) agentScopeSubtitle.textContent = data.subtitle;
            if (agentScopeBody) agentScopeBody.textContent = data.body;

            agentScopeModal.classList.add('open');
            if (agentScopeTimer) clearTimeout(agentScopeTimer);
            agentScopeTimer = setTimeout(() => closeAgentScope(), 7000);
        }

        function closeAgentScope() {
            if (!agentScopeModal) return;
            agentScopeModal.classList.remove('open');
            if (agentScopeTimer) clearTimeout(agentScopeTimer);
        }

        async function loadLastRun() {
            try {
                const res = await fetch('/api/history?limit=1');
                if (!res.ok) throw new Error('History unavailable');
                const runs = await res.json();

                if (!Array.isArray(runs) || runs.length === 0) {
                    setIdleState('Ready for analysis. No prior runs yet.');
                    return;
                }

                const lastRun = runs[0];
                const detailsRes = await fetch(`/api/history/${lastRun.id}`);
                const details = await detailsRes.json();
                if (!detailsRes.ok || details?.error) {
                    setIdleState('Ready for analysis.');
                    return;
                }

                let metadata = {};
                try {
                    metadata = details.metadata ? JSON.parse(details.metadata) : {};
                } catch (_) {
                    metadata = {};
                }

                const data = {
                    ticker: details.ticker,
                    health_score: details.health_score ?? 50,
                    computed_metrics: {},
                    forensic_flags: [],
                    qualitative_report: '',
                    qualitative_dimensions: Array.isArray(metadata.qualitative_dimensions) ? metadata.qualitative_dimensions : null,
                    qualitative_unfair_advantage: typeof metadata.qualitative_unfair_advantage === 'string' ? metadata.qualitative_unfair_advantage : null,
                    growth_drivers: Array.isArray(metadata.growth_drivers) ? metadata.growth_drivers : null,
                    skeptic_alerts: Array.isArray(metadata.skeptic_alerts) ? metadata.skeptic_alerts : null,
                    bear_thesis: '',
                    final_verdict: details.final_report || 'No report stored for this run.',
                    run_date: details.run_date,
                    run_time: details.run_time,
                    verdict: details.verdict,
                    mode: details.mode
                };

                state.currentTicker = details.ticker;
                state.analysisData = data;
                tickerDisplay.textContent = details.ticker;

                const modePill = document.getElementById('modePill');
                if (modePill && details.mode) {
                    modePill.classList.remove('hidden');
                    modePill.textContent = details.mode.toUpperCase();
                }

                const normalizedMode = String(details.mode || '').toLowerCase();
                if (normalizedMode === 'fast' || normalizedMode === 'deep') {
                    setAnalysisMode(normalizedMode);
                }

                handleAnalysisComplete(data, { silent: true });
            } catch (e) {
                setIdleState('Ready for analysis.');
            }
        }

        function setIdleState(message) {
            if (heroSpinner) {
                heroSpinner.classList.remove('animate-spin');
                heroSpinner.classList.add('border-primary/40');
            }
            if (heroLoadingText && message) {
                heroLoadingText.textContent = message;
            }
        }

        // Handle analysis complete
        function handleAnalysisComplete(data, options = {}) {
            const { silent = false } = options;
            state.analysisData = data;
            stopHeroTimeline();
            
            // Update hero panel
            document.getElementById('heroLoading').classList.add('hidden');
            document.getElementById('heroContent').classList.remove('hidden');
            document.getElementById('heroMetrics').classList.remove('hidden');

            // Determine sentiment class
            const healthScore = data.health_score || 50;
            const isBullish = healthScore >= 60;
            const heroPanel = document.getElementById('heroPanel');
            
            if (isBullish) {
                heroPanel.classList.add('sentiment-glow-bullish');
                document.getElementById('globalSentiment').textContent = 'High Conviction';
                document.getElementById('globalSentiment').className = 'text-primary font-serif italic text-lg font-medium';
            } else if (healthScore >= 40) {
                document.getElementById('globalSentiment').textContent = 'Moderate';
                document.getElementById('globalSentiment').className = 'text-accent font-serif italic text-lg font-medium';
            } else {
                heroPanel.classList.add('sentiment-glow-bearish');
                document.getElementById('globalSentiment').textContent = 'High Risk';
                document.getElementById('globalSentiment').className = 'text-secondary font-serif italic text-lg font-medium';
            }

            // Set main recommendation
            const verdict = extractVerdict(data.final_verdict);
            document.getElementById('mainRecommendation').textContent = verdict.title;
            document.getElementById('mainSummary').innerHTML = verdict.summary;
            updateLandscapeHighlights(data);

            // Set metrics
            document.getElementById('healthScore').textContent = healthScore;
            updateRiskRating(healthScore);

            // Update sentiment circle
            const sentimentPercent = Math.min(100, Math.max(0, healthScore));
            const strokeOffset = 283 - (283 * sentimentPercent / 100);
            const sentimentCircle = document.getElementById('sentimentCircle');
            sentimentCircle.style.strokeDashoffset = strokeOffset;
            
            if (isBullish) {
                sentimentCircle.classList.remove('text-secondary', 'text-accent');
                sentimentCircle.classList.add('text-primary');
                document.getElementById('sentimentLabel').textContent = 'Bullish';
                document.getElementById('sentimentLabel').className = 'text-[10px] font-bold text-primary uppercase tracking-widest';
            } else if (healthScore >= 40) {
                sentimentCircle.classList.remove('text-secondary', 'text-primary');
                sentimentCircle.classList.add('text-accent');
                document.getElementById('sentimentLabel').textContent = 'Neutral';
                document.getElementById('sentimentLabel').className = 'text-[10px] font-bold text-accent uppercase tracking-widest';
            } else {
                sentimentCircle.classList.remove('text-secondary', 'text-primary', 'text-accent');
                sentimentCircle.classList.add('text-secondary');
                document.getElementById('sentimentLabel').textContent = 'Bearish';
                document.getElementById('sentimentLabel').className = 'text-[10px] font-bold text-secondary uppercase tracking-widest';
            }
            
            document.getElementById('sentimentPercent').textContent = `${sentimentPercent}%`;

            // Update additional metrics
            const metrics = data.computed_metrics || {};
            document.getElementById('financialHealth').textContent = healthScore >= 60 ? 'Strong' : healthScore >= 40 ? 'Moderate' : 'Weak';
            document.getElementById('healthBar').style.width = `${sentimentPercent}%`;
            document.getElementById('healthBar').className = `h-full transition-all duration-1000 ${isBullish ? 'bg-primary/70' : healthScore >= 40 ? 'bg-accent/70' : 'bg-secondary/70'}`;
            document.getElementById('ruleOf40').textContent = metrics.rule_of_40 ? `${metrics.rule_of_40.toFixed(1)}` : '--';

            // Qualitative dimensions (under donut, next to Rule of 40)
            renderQualitativeDimensions(data?.qualitative_dimensions, data?.qualitative_unfair_advantage);

            // Update growth drivers
            updateGrowthDrivers(data);

            // Update skeptic's corner
            updateSkepticCorner(data);

            const ts = document.getElementById('dataTimestamp');
            if (ts) {
                if (data.run_date || data.run_time) {
                    ts.textContent = `${data.run_date || ''} ${data.run_time || ''}`.trim();
                } else {
                    const now = new Date();
                    ts.textContent = now.toLocaleString();
                }
            }

            if (!silent) {
                // Final chat message
                addChatMessage('ai', `
                    Analysis complete for <span class="text-gray-900 dark:text-white font-bold">${state.currentTicker}</span>. 
                    Health Score: <span class="text-primary font-bold">${healthScore}/100</span>. 
                    <button onclick="openReportModal()" class="text-primary underline">View full memo →</button>
                `);
            }

            // Store for follow-up
            if (!silent) {
                state.chatHistory = [];
            }
        }

        function updateLandscapeHighlights(data) {
            const thesisEl = document.getElementById('thesisHighlights');
            const riskEl = document.getElementById('riskHighlights');
            if (!thesisEl || !riskEl) return;

            const report = (data?.final_verdict || '').toString();
            const qualitative = (data?.qualitative_report || '').toString();
            const risks = Array.isArray(data?.forensic_flags) ? data.forensic_flags : [];
            const bear = data?.bear_thesis;

            const thesisSentences = extractSentences(report, 6)
                .concat(extractSentences(qualitative, 4))
                .filter(s => !isRedundantHeader(s));
            const thesisList = thesisSentences.length ? thesisSentences.slice(0, 3) : ['Summary will appear after analysis completes.'];

            const riskItems = [];
            risks.slice(0, 3).forEach(r => riskItems.push(r));
            if (Array.isArray(bear)) {
                bear.slice(0, 2).forEach((shot) => {
                    if (shot?.trigger_event) {
                        riskItems.push(`${shot.trigger_event}: ${shot.description || ''}`.trim());
                    }
                });
            } else if (typeof bear === 'string') {
                extractSentences(bear, 2).forEach(r => riskItems.push(r));
            }
            if (!riskItems.length) {
                riskItems.push('No critical red flags surfaced; monitor execution and competitive pressures.');
            }

            thesisEl.textContent = thesisList.join(' ');
            riskEl.textContent = riskItems.slice(0, 2).join(' ');
        }

        function extractSentences(text, limit = 3) {
            if (!text) return [];
            const cleaned = text.replace(/[#*_`]/g, ' ').replace(/\s+/g, ' ').trim();
            const sentences = cleaned.split(/(?<=[.!?])\s+/).filter(Boolean);
            return sentences.slice(0, limit);
        }

        function isRedundantHeader(sentence) {
            const s = sentence.toLowerCase();
            return s.includes('investment memo') || s.includes('executive summary') || s.includes('date:') || s.includes('from:') || s.includes('to:');
        }

        function renderQualitativeDimensions(items, unfairAdvantage) {
            const safe = Array.isArray(items) && items.length ? items : [
                { dimension: 'Durability', thesis_label: 'Awaiting signal', metric_integration: '—', explanation: '—' },
                { dimension: 'Execution', thesis_label: 'Awaiting signal', metric_integration: '—', explanation: '—' },
                { dimension: 'Relevance', thesis_label: 'Awaiting signal', metric_integration: '—', explanation: '—' },
                { dimension: 'Context', thesis_label: 'Awaiting signal', metric_integration: '—', explanation: '—' }
            ];

            if (ruleOf40SummaryEl) {
                const summary = safe.slice(0, 4).map((row) => {
                    const d = (row?.dimension ?? '').toString();
                    const mi = (row?.metric_integration ?? row?.metricIntegration ?? '').toString();
                    return `${d}: ${mi || '—'}`;
                }).join(' · ');
                ruleOf40SummaryEl.textContent = summary ? `— ${summary}` : '';
            }

            if (!qualitativeDimensionsEl) return;

            qualitativeDimensionsEl.innerHTML = safe.slice(0, 4).map((row) => {
                const d = (row?.dimension ?? '').toString();
                const thesis = (row?.thesis_label ?? row?.thesisLabel ?? '').toString();
                const mi = (row?.metric_integration ?? row?.metricIntegration ?? '').toString();
                const ex = (row?.explanation ?? '').toString();
                const warn = (row?.warning ?? '').toString();

                const warningHtml = warn ? `<div class="mt-1 text-[11px] font-semibold text-secondary">${escapeHtml(warn)}</div>` : '';

                return `
                    <div class="space-y-1">
                        <div class="text-[11px] uppercase tracking-widest text-gray-400">${escapeHtml(d || '—')}</div>
                        <div class="text-sm font-semibold text-gray-900 dark:text-white">${escapeHtml(thesis || '—')}</div>
                        <div class="text-xs text-gray-600 dark:text-gray-300">${escapeHtml(mi || '—')}</div>
                        ${warningHtml}
                    </div>
                `;
            }).join('');

            if (qualitativeUnfairAdvantageEl) {
                const ua = (typeof unfairAdvantage === 'string' && unfairAdvantage.trim().length) ? unfairAdvantage.trim() : '';
                if (ua) {
                    qualitativeUnfairAdvantageEl.classList.remove('hidden');
                    qualitativeUnfairAdvantageEl.innerHTML = `<span class="text-gray-400 font-semibold">Unfair Advantage:</span> ${escapeHtml(ua.replace(/^Unfair Advantage:\\s*/i, ''))}`;
                } else {
                    qualitativeUnfairAdvantageEl.classList.add('hidden');
                    qualitativeUnfairAdvantageEl.textContent = '';
                }
            }

        }

        function escapeHtml(str) {
            return String(str)
                .replaceAll('&', '&amp;')
                .replaceAll('<', '&lt;')
                .replaceAll('>', '&gt;')
                .replaceAll('"', '&quot;')
                .replaceAll("'", '&#39;');
        }

        // Extract verdict from final report
        function extractVerdict(report) {
            if (!report) return { title: 'Analysis Complete', summary: 'Review the detailed report for insights.' };
            
            // Try to extract a main recommendation
            const buyMatch = /\b(BUY|STRONG BUY|ACCUMULATE)\b/i.test(report);
            const holdMatch = /\b(HOLD|WATCH|NEUTRAL)\b/i.test(report);
            const sellMatch = /\b(SELL|AVOID|REDUCE)\b/i.test(report);

            let title = 'Analysis Complete';
            if (buyMatch) title = 'Strategic Accumulation Advised';
            else if (holdMatch) title = 'Hold & Monitor Recommended';
            else if (sellMatch) title = 'Caution Recommended';

            // Extract first substantive paragraph as summary
            const paragraphs = report.split(/\n\n+/).filter(p => p.length > 50);
            let summary = paragraphs[0] || report.substring(0, 300);
            
            // Clean up markdown
            summary = summary.replace(/[#*_]/g, '').substring(0, 250);

            return { title, summary };
        }

        // Update risk rating display
        function updateRiskRating(healthScore) {
            const container = document.getElementById('riskRating');
            let rating, color, dots;

            if (healthScore >= 70) {
                rating = 'Low';
                color = 'text-primary';
                dots = 1;
            } else if (healthScore >= 50) {
                rating = 'Moderate';
                color = 'text-accent';
                dots = 2;
            } else {
                rating = 'High';
                color = 'text-secondary';
                dots = 3;
            }

            container.innerHTML = `
                <span class="text-xl font-sans font-bold ${color}">${rating}</span>
                <div class="flex gap-0.5">
                    ${Array(dots).fill(`<div class="w-1.5 h-3 ${color.replace('text-', 'bg-')} rounded-full"></div>`).join('')}
                    ${Array(3 - dots).fill('<div class="w-1.5 h-3 bg-black/10 rounded-full"></div>').join('')}
                </div>
            `;
        }

        // Update growth drivers panel
        function updateGrowthDrivers(data) {
            const container = document.getElementById('growthDrivers');
            if (!container) return;

            const fromAgent = Array.isArray(data.growth_drivers) && data.growth_drivers.length
                ? data.growth_drivers
                : null;

            // Fallback (older runs)
            const drivers = fromAgent || (() => {
                const d = [];
                const roic = data.computed_metrics?.roic;
                const rule40 = data.computed_metrics?.rule_of_40;
                if (typeof roic === 'number' && roic > 10) {
                    d.push({ title: 'Strong Returns on Capital', metric: `ROIC: ${roic.toFixed(1)}%`, description: 'Efficient capital deployment and competitive advantage.', icon: 'trending_up', tone: 'primary' });
                }
                if (typeof rule40 === 'number' && rule40 > 40) {
                    d.push({ title: 'Rule of 40 Exceeded', metric: `Rule of 40: ${rule40.toFixed(1)}`, description: 'Combined growth + profitability signals high-quality growth.', icon: 'rocket_launch', tone: 'accent' });
                }
                if (!d.length) {
                    d.push({ title: 'Analysis Insights', metric: '', description: 'Review the full memo for detailed growth drivers and opportunities.', icon: 'analytics', tone: 'primary' });
                }
                return d;
            })();

            container.innerHTML = drivers.slice(0, 3).map((d) => {
                const tone = (d?.tone || '').toString();
                const icon = d?.icon || 'analytics';
                const title = d?.title || 'Insight';
                const metric = d?.metric || '';
                const desc = d?.description || '';

                const toneClasses =
                    tone === 'accent' ? 'text-accent' :
                    tone === 'secondary' ? 'text-secondary' :
                    'text-primary';

                return `
                    <div class="bg-[#EAE8E4] dark:bg-[#2A2A2A] p-5 rounded-2xl flex gap-4 items-start">
                        <div class="w-10 h-10 rounded-2xl bg-white/60 dark:bg-black/20 flex items-center justify-center flex-shrink-0">
                            <span class="material-symbols-outlined ${toneClasses}">${escapeHtml(icon)}</span>
                        </div>
                        <div>
                            <div class="text-sm font-bold text-gray-900 dark:text-white">${escapeHtml(title)}</div>
                            ${metric ? `<div class="text-xs font-semibold ${toneClasses} mt-1">${escapeHtml(metric)}</div>` : ''}
                            ${desc ? `<div class="text-xs text-gray-600 dark:text-gray-400 mt-1 leading-relaxed">${escapeHtml(desc)}</div>` : ''}
                        </div>
                    </div>
                `;
            }).join('');
        }

        // Update skeptic's corner panel
        function updateSkepticCorner(data) {
            const container = document.getElementById('skepticContent');
            if (!container) return;

            const fromAgent = Array.isArray(data.skeptic_alerts) && data.skeptic_alerts.length
                ? data.skeptic_alerts
                : null;

            const alerts = fromAgent || (() => {
                const flags = Array.isArray(data.forensic_flags) ? data.forensic_flags : [];
                const list = flags.slice(0, 2).map((flag) => ({
                    title: (String(flag).split(':')[0] || 'Risk Detected').trim(),
                    metric: '',
                    description: String(flag),
                    icon: 'warning',
                    tone: 'secondary'
                }));
                if (!list.length) {
                    list.push({
                        title: 'No Major Red Flags',
                        metric: '',
                        description: 'No critical risks surfaced; monitor execution and competitive pressures.',
                        icon: 'verified_user',
                        tone: 'neutral'
                    });
                }
                return list;
            })();

            container.innerHTML = alerts.slice(0, 3).map((r) => {
                const tone = (r?.tone || '').toString();
                const icon = r?.icon || 'warning';
                const title = r?.title || 'Risk';
                const metric = r?.metric || '';
                const desc = r?.description || '';

                const toneClasses =
                    tone === 'neutral' ? 'text-gray-500' :
                    'text-secondary';

                return `
                    <div class="bg-[#EAE8E4] dark:bg-[#2A2A2A] p-5 rounded-2xl flex gap-4 items-start">
                        <div class="w-10 h-10 rounded-2xl bg-white/60 dark:bg-black/20 flex items-center justify-center flex-shrink-0">
                            <span class="material-symbols-outlined ${toneClasses}">${escapeHtml(icon)}</span>
                        </div>
                        <div>
                            <div class="text-sm font-bold text-gray-900 dark:text-white">${escapeHtml(title)}</div>
                            ${metric ? `<div class="text-xs font-semibold ${toneClasses} mt-1">${escapeHtml(metric)}</div>` : ''}
                            ${desc ? `<div class="text-xs text-gray-600 dark:text-gray-400 mt-1 leading-relaxed">${escapeHtml(desc)}</div>` : ''}
                        </div>
                    </div>
                `;
            }).join('');
        }

        // Add message to chat
        function addChatMessage(type, content) {
            const quickCommands = chatContainer.querySelector('.mt-auto');
            const bubble = document.createElement('div');
            bubble.className = type === 'user' ? 'chat-bubble-user' : 'chat-bubble-ai';
            bubble.innerHTML = content;
            chatContainer.insertBefore(bubble, quickCommands);
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }

        // Quick command shortcuts
        function setQuickCommand(type) {
            const commands = {
                risk: 'What are the main risk factors?',
                peers: 'How does this compare to peers?',
                projection: 'What are the growth projections?'
            };
            if (state.currentTicker && state.analysisData) {
                openFollowUpModal();
                document.getElementById('followUpInput').value = commands[type];
            }
        }

        // Follow-up modal functions
        function openFollowUpModal() {
            document.getElementById('followUpModal').classList.remove('hidden');
        }

        function closeFollowUpModal() {
            document.getElementById('followUpModal').classList.add('hidden');
        }

        function selectAgent(agent) {
            state.selectedAgent = agent;
            document.querySelectorAll('.agent-btn').forEach(btn => {
                if (btn.dataset.agent === agent) {
                    btn.className = 'agent-btn px-3 py-1.5 rounded-full border border-primary/30 bg-primary/10 text-xs text-primary';
                } else {
                    btn.className = 'agent-btn px-3 py-1.5 rounded-full border border-border-light dark:border-border-dark bg-white/70 text-xs';
                }
            });
        }

        async function handleFollowUpSubmit(e) {
            e.preventDefault();
            const input = document.getElementById('followUpInput');
            const question = input.value.trim();
            if (!question || !state.analysisData) return;

            input.value = '';
            const chatEl = document.getElementById('followUpChat');

            // Add user message
            chatEl.innerHTML += `<div class="chat-bubble-user">${question}</div>`;

            // Add loading
            const loadingId = 'loading-' + Date.now();
            chatEl.innerHTML += `<div id="${loadingId}" class="chat-bubble-ai"><span class="text-primary">Thinking...</span></div>`;
            chatEl.scrollTop = chatEl.scrollHeight;

            try {
                const response = await fetch('/api/follow-up', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        agent: state.selectedAgent,
                        ticker: state.currentTicker,
                        question: question,
                        context: state.analysisData.final_verdict,
                        metrics: state.analysisData.computed_metrics
                    })
                });

                const data = await response.json();
                document.getElementById(loadingId).innerHTML = `
                    <div class="text-xs text-primary font-bold mb-1">${state.selectedAgent.charAt(0).toUpperCase() + state.selectedAgent.slice(1)}</div>
                    ${marked.parse(data.response)}
                `;
            } catch (error) {
                document.getElementById(loadingId).innerHTML = `<span class="text-accent">Error: ${error.message}</span>`;
            }

            chatEl.scrollTop = chatEl.scrollHeight;
        }

        // Report modal
        function openReportModal() {
            if (!state.analysisData?.final_verdict) return;
            document.getElementById('reportContent').innerHTML = marked.parse(state.analysisData.final_verdict);
            document.getElementById('reportModal').classList.remove('hidden');
        }

        function closeReportModal() {
            document.getElementById('reportModal').classList.add('hidden');
        }

        // History
        async function openHistoryModal() {
            closeDrawers();
            document.getElementById('historyModal').classList.remove('hidden');
            await loadHistory();
        }

        function closeHistoryModal() {
            document.getElementById('historyModal').classList.add('hidden');
        }

        async function loadHistory() {
            const listEl = document.getElementById('historyList');
            if (!listEl) return;

            listEl.innerHTML = `
                <div class="p-4 rounded-2xl bg-surface-light dark:bg-surface-dark border border-border-light dark:border-border-dark shimmer">
                    <p class="text-gray-500 text-sm">Loading history...</p>
                </div>
            `;

            try {
                const res = await fetch('/api/history?limit=50');
                const runs = await res.json();

                if (!Array.isArray(runs) || runs.length === 0) {
                    listEl.innerHTML = `
                        <div class="p-6 rounded-2xl bg-surface-light dark:bg-surface-dark border border-border-light dark:border-border-dark text-center">
                            <p class="text-gray-500 font-bold">No runs yet</p>
                            <p class="text-gray-500 text-sm mt-1">Run an analysis to populate history.</p>
                        </div>
                    `;
                    return;
                }

                listEl.innerHTML = runs.map((r) => {
                    const verdict = (r.verdict || '—').toUpperCase();
                    const score = (r.health_score ?? '--');
                    const when = `${r.run_date || ''} ${r.run_time || ''}`.trim();
                    const mode = (r.mode || 'Deep');

                    const verdictColor =
                        verdict.includes('BUY') ? 'text-primary' :
                        verdict.includes('WATCH') || verdict.includes('HOLD') ? 'text-accent' :
                        verdict.includes('AVOID') || verdict.includes('SELL') ? 'text-secondary' :
                        'text-gray-500';

                    return `
                        <button class="w-full text-left p-4 rounded-2xl bg-surface-light dark:bg-surface-dark border border-border-light dark:border-border-dark hover:bg-white/70 dark:hover:bg-surface-dark transition-all" onclick="openHistoryRun(${r.id})">
                            <div class="flex items-center justify-between gap-3">
                                <div class="min-w-0">
                                    <div class="flex items-center gap-2">
                                        <span class="font-sans font-bold text-gray-900 dark:text-white tracking-tight">${r.ticker}</span>
                                        <span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-widest border border-border-light dark:border-border-dark bg-white/70 dark:bg-gray-700 text-gray-700 dark:text-gray-200">${mode}</span>
                                    </div>
                                    <div class="text-xs text-gray-500 mt-1">${when}</div>
                                </div>
                                <div class="text-right flex-shrink-0">
                                    <div class="text-xs font-bold ${verdictColor}">${verdict}</div>
                                    <div class="text-xs text-gray-500 mt-1">Health: <span class="text-gray-900 dark:text-white font-bold">${score}</span></div>
                                </div>
                            </div>
                        </button>
                    `;
                }).join('');
            } catch (e) {
                listEl.innerHTML = `
                    <div class="p-6 rounded-2xl bg-accent/10 border border-accent/20">
                        <p class="text-gray-900 dark:text-white font-bold">Couldn’t load history</p>
                        <p class="text-gray-500 text-sm mt-1">${e.message}</p>
                    </div>
                `;
            }
        }

        async function openHistoryRun(runId) {
            try {
                const res = await fetch(`/api/history/${runId}`);
                const run = await res.json();
                if (run?.error) throw new Error(run.error);

                // Show report
                document.getElementById('reportContent').innerHTML = marked.parse(run.final_report || 'No report stored for this run.');
                document.getElementById('reportModal').classList.remove('hidden');

                // Quick CTA to re-run
                addChatMessage('ai', `Loaded prior memo for <span class="text-gray-900 dark:text-white font-bold">${run.ticker}</span>. <button onclick="startAnalysis('${run.ticker}')" class="text-primary underline">Re-run analysis →</button>`);
            } catch (e) {
                addChatMessage('ai', `<span class="text-accent">History Error:</span> ${e.message}`);
            } finally {
                closeHistoryModal();
            }
        }
