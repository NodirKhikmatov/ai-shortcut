document.addEventListener("DOMContentLoaded", () => {
    const processBtn = document.getElementById("processBtn");
    const youtubeUrlInput = document.getElementById("youtubeUrl");
    const maxClipsSelect = document.getElementById("maxClips");
    const layoutSelect = document.getElementById("layoutSelect");
    const whisperModelSelect = document.getElementById("whisperModel");
    
    const progressCard = document.getElementById("progressCard");
    const progressStage = document.getElementById("progressStage");
    const progressPercent = document.getElementById("progressPercent");
    const progressBarFill = document.getElementById("progressBarFill");
    
    const gallerySection = document.getElementById("gallerySection");
    const galleryGrid = document.getElementById("galleryGrid");
    const galleryTitle = document.getElementById("galleryTitle");
    const resetSessionBtn = document.getElementById("resetSessionBtn");

    let currentTaskId = localStorage.getItem("active_shorts_task_id");
    let pollInterval = null;

    if (currentTaskId) {
        checkAndResumeTask(currentTaskId);
    }

    processBtn.addEventListener("click", async () => {
        const url = youtubeUrlInput.value.trim();

        if (!url) {
            alert("Iltimos, haqiqiy YouTube link kiriting.");
            return;
        }

        processBtn.disabled = true;
        processBtn.innerHTML = "⏳ Pipeline ishga tushmoqda...";
        
        progressCard.style.display = "flex";
        progressStage.innerText = "Step 1/10: Link tekshirilmoqda...";
        progressPercent.innerText = "5%";
        progressBarFill.style.width = "5%";
        
        gallerySection.style.display = "none";
        galleryGrid.innerHTML = "";

        try {
            const response = await fetch("/api/process", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    url: url,
                    max_clips: parseInt(maxClipsSelect.value),
                    layout: layoutSelect.value,
                    whisper_model: whisperModelSelect ? whisperModelSelect.value : "base"
                })
            });

            const data = await response.json();

            if (!response.ok || data.error) {
                alert(`Xatolik: ${data.error || "Pipeline boshlanmadi."}`);
                resetUI();
                return;
            }

            currentTaskId = data.task_id;
            localStorage.setItem("active_shorts_task_id", currentTaskId);
            startStatusPolling(currentTaskId);

        } catch (err) {
            alert(`Tarmoq xatoligi: ${err.message}`);
            resetUI();
        }
    });

    if (resetSessionBtn) {
        resetSessionBtn.addEventListener("click", () => {
            localStorage.removeItem("active_shorts_task_id");
            if (pollInterval) clearInterval(pollInterval);
            progressCard.style.display = "none";
            gallerySection.style.display = "none";
            youtubeUrlInput.value = "";
            resetUI();
        });
    }

    async function checkAndResumeTask(taskId) {
        try {
            const response = await fetch(`/api/status/${taskId}`);
            if (!response.ok) {
                localStorage.removeItem("active_shorts_task_id");
                return;
            }
            const status = await response.json();
            
            if (status.state === "completed") {
                progressCard.style.display = "flex";
                progressPercent.innerText = "100%";
                progressBarFill.style.width = "100%";
                progressStage.innerText = "🎉 Barcha Shorts videolari tayyor!";
                renderGeneratedClips(status.result);
            } else if (status.state === "running" || status.state === "queued") {
                processBtn.disabled = true;
                processBtn.innerHTML = "⏳ Tayyorlanmoqda...";
                progressCard.style.display = "flex";
                startStatusPolling(taskId);
            } else {
                localStorage.removeItem("active_shorts_task_id");
            }
        } catch (e) {
            console.error("Resume task error:", e);
        }
    function startStatusPolling(taskId) {
        if (pollInterval) clearInterval(pollInterval);
        let consecutiveErrors = 0;

        pollInterval = setInterval(async () => {
            try {
                const response = await fetch(`/api/status/${taskId}`);
                if (!response.ok) {
                    consecutiveErrors++;
                    if (consecutiveErrors > 5) {
                        clearInterval(pollInterval);
                        localStorage.removeItem("active_shorts_task_id");
                        resetUI();
                    }
                    return;
                }
                consecutiveErrors = 0;
                const status = await response.json();

                if (status.stage) {
                    progressStage.innerText = status.stage;
                }
                if (status.percent !== undefined) {
                    progressPercent.innerText = `${status.percent}%`;
                    progressBarFill.style.width = `${status.percent}%`;
                }

                if (status.state === "completed") {
                    clearInterval(pollInterval);
                    localStorage.removeItem("active_shorts_task_id");
                    progressPercent.innerText = "100%";
                    progressBarFill.style.width = "100%";
                    progressStage.innerText = "🎉 Barcha Shorts videolari muvaffaqiyatli ishlandi!";
                    
                    renderGeneratedClips(status.result);
                    resetUI();
                } else if (status.state === "failed") {
                    clearInterval(pollInterval);
                    localStorage.removeItem("active_shorts_task_id");
                    alert(`Xatolik yuz berdi: ${status.error}`);
                    progressStage.innerText = `❌ Xato: ${status.error}`;
                    resetUI();
                }

            } catch (err) {
                console.error("Polling error:", err);
                consecutiveErrors++;
                if (consecutiveErrors > 5) {
                    clearInterval(pollInterval);
                    localStorage.removeItem("active_shorts_task_id");
                    resetUI();
                }
            }
        }, 3000);
    }

    function renderGeneratedClips(result) {
        if (!result || !result.clips || result.clips.length === 0) {
            return;
        }

        galleryTitle.innerText = `📱 Tayyor 9:16 Shorts Videolar (${result.clips.length} ta klip)`;
        galleryGrid.innerHTML = "";

        result.clips.forEach((clip, index) => {
            const card = document.createElement("div");
            card.className = "short-card";

            const downloadUrl = `/api/download/${encodeURIComponent(result.folder_name)}/${encodeURIComponent(clip.output_filename)}`;

            const bios = clip.bios || {
                youtube: `🔥 ${clip.title}\n\n${clip.reason}\n\n#Shorts #Viral #Trending`,
                instagram: `${clip.title} 💡\n\n${clip.reason}\n\n#reels #explore #viral`,
                tiktok: `${clip.title} 😱🔥 #fyp #foryou #viral`
            };

            const cardId = `clip_${index}`;

            card.innerHTML = `
                <div class="video-wrapper">
                    <span class="rank-badge">Rank #${index + 1}</span>
                    <span class="score-badge">★ ${clip.score}/10</span>
                    <video controls preload="none">
                        <source src="${downloadUrl}" type="video/mp4">
                        Brauzeringiz video ijro etishni qo'llab-quvvatlamaydi.
                    </video>
                </div>
                <div class="short-info">
                    <div class="short-title">${clip.title}</div>
                    <div class="short-meta">
                        <span>⏱️ ${clip.start_time}s - ${clip.end_time}s (${clip.duration}s)</span>
                    </div>
                    <div class="short-reason">💡 ${clip.reason}</div>

                    <!-- Social Bios & Captions Widget -->
                    <div class="social-bios-box">
                        <div class="bio-tabs">
                            <button class="bio-tab-btn active" onclick="switchBioTab('${cardId}', 'youtube')">🔴 YouTube</button>
                            <button class="bio-tab-btn" onclick="switchBioTab('${cardId}', 'instagram')">📸 Instagram</button>
                            <button class="bio-tab-btn" onclick="switchBioTab('${cardId}', 'tiktok')">🎵 TikTok</button>
                        </div>
                        <textarea id="${cardId}_bio_text" class="bio-textarea" readonly>${bios.youtube}</textarea>
                        <button class="btn-copy-bio" onclick="copyBioText('${cardId}')">
                            📋 Bio & Hashtaglarni nusxalash
                        </button>
                    </div>

                    <a href="${downloadUrl}" download="${clip.output_filename}" class="btn-download">
                        💾 Videoni Yuklab Olish (MP4)
                    </a>
                </div>
            `;

            card.dataset.yt = bios.youtube;
            card.dataset.ig = bios.instagram;
            card.dataset.tt = bios.tiktok;
            card.id = cardId;

            galleryGrid.appendChild(card);
        });

        gallerySection.style.display = "flex";
        gallerySection.scrollIntoView({ behavior: "smooth" });
    }

    window.switchBioTab = function(cardId, platform) {
        const card = document.getElementById(cardId);
        if (!card) return;
        const textarea = document.getElementById(`${cardId}_bio_text`);
        const btns = card.querySelectorAll(".bio-tab-btn");
        
        btns.forEach(b => b.classList.remove("active"));
        
        if (platform === "youtube") {
            textarea.value = card.dataset.yt;
            btns[0].classList.add("active");
        } else if (platform === "instagram") {
            textarea.value = card.dataset.ig;
            btns[1].classList.add("active");
        } else if (platform === "tiktok") {
            textarea.value = card.dataset.tt;
            btns[2].classList.add("active");
        }
    };

    window.copyBioText = function(cardId) {
        const textarea = document.getElementById(`${cardId}_bio_text`);
        if (!textarea) return;
        textarea.select();
        navigator.clipboard.writeText(textarea.value).then(() => {
            const btn = document.querySelector(`#${cardId} .btn-copy-bio`);
            if (btn) {
                const origText = btn.innerHTML;
                btn.innerHTML = "✅ Nusxalandi!";
                btn.style.background = "#10b981";
                btn.style.color = "#fff";
                setTimeout(() => {
                    btn.innerHTML = origText;
                    btn.style.background = "";
                    btn.style.color = "";
                }, 2000);
            }
        });
    };

    function resetUI() {
        processBtn.disabled = false;
        processBtn.innerHTML = "🚀 Ishlov berishni boshlash";
    }
});
