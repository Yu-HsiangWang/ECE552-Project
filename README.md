# ECE552 課程專案：在 gem5 重現 Hawkeye 與 Mockingjay 快取替換策略

## 目前狀態與交接（2026-12-06，接手先讀這節）

- **時程**：期末簡報 12-04 上台；期末報告約 12-06 截止，不收遲交。
- **實驗全部完成**，不需要再跑 EC2。最完整的結果與分析在 `results/07_final_runs.md`，所有 SPEC 數字在 `results/06_all_policies.csv`。
- **期末報告**：`FinalReport/ECE552_Final_Report.tex`（PDF 同目錄）。
  - IEEEtran conference、11pt、1 吋邊界，8 頁含參考文獻，第 8 頁只剩約 5 行，要加內容得先刪。
  - 用 tectonic 編譯（12-05 的 PDF 用 pdflatex 編，版面相同）。Fig. 2 由 `FinalReport/fig/make_figs.py` 產生（高 2.5 吋），需要 matplotlib。
- **老師對期末簡報的意見**（12-05 已改進報告）：
  - 數據要寫清楚、標註清楚：Methodology 有指標定義，每張表圖的 caption 寫明單位、來源（gem5 或離線模型）、哪些策略是 gem5 內建。
  - 「omnetpp：LRU 已經接近 OPT」不能只講觀察，要給原因：見報告 VIII-A 與 Table IV（99% 的 LRU miss 是 first use；量測區落在建網路階段）。
- **期末簡報**：10 頁，做在 claude.ai 的 Slides artifact 上，可從頁面匯出 .pptx。連結不放在這個公開 repo。
  - 原始檔在 `Presentation/deck/`，逐頁文字與英文講稿在 `Presentation/slides_outline.md`。
  - 老師要求上台不要太技術，要讓同學都聽得懂。
- **老師對 status report 的要求**（報告第 IV 節開頭和簡報第 4 頁已處理）：
  - 寫清楚哪些來自開源碼或 gem5、哪些是我們做的。
  - LRU、SRRIP、BRRIP、DRRIP、SHiP 是 gem5 內建，我們沒有實作也沒有修改，只做設定。
  - 「能不能在 gem5 實作」不算研究問題。
- **分工寫法**（12-06 定案）：Mockingjay 的 gem5 code 由 Endong 與 Xiaotian 合寫，Xiaotian 設計 gem5 上的實作方式並寫參考模型；Vito 負責 Hawkeye、Hawkeye 驗證、Mockingjay 的 SPEC 驗證、審查與重現、trace 分析。
- **報告數字**：一律以 repo 為準，repo 沒有的不寫。推算出的數字由 `tools/report_numbers.py` 重算，結果在 `results/08_report_numbers.md`。
- **規則**：
  - 先 fetch 再直接推 main。commit 只用 Yu-Hsiang Wang 的身分，不加 Co-Authored-By。
  - `local/` 與 `*.pem` 不進 git。
  - CRC2 的 Hawkeye 原始碼（UT 授權）不放進 repo，也不複製 ChampSim 版 Mockingjay 的程式碼。
- **剩下的事**：組員審閱報告、決定簡報誰講哪幾頁。

## 早期紀錄

- 課程規定原文：`local/ECE552_Project.md`（不進 git）
- 原訂截止：2026-12-03（proposal 需重交、status report、presentation、final report 4–8 頁），後來簡報改為 12-04、報告約 12-06。
- 可以只重現一篇論文或一個架構，不必創新。
- **10-29 定題：Hawkeye（Jain & Lin, ISCA 2016），在 gem5 實作。** 往年課程專案有「DRRIP and BRRIP Caching」（見課程規定原文），proposal 要交代差別；RRIP 當基準。
- 以下候選清單保留作紀錄。

## CEI 現任 PhD 的架構論文（2025–2026，cei.pratt.duke.edu/publications）

| 論文 | 第一作者 | 類型 | 模擬方式 |
|---|---|---|---|
| Ecco, ISCA 2025（LLM 資料的熵感知快取壓縮） | Feng Cheng | GPU 記憶體階層（L1–L2–HBM 之間的壓縮/解壓縮器） | 改 Accel-Sim / GPGPU-Sim 4.0；RTL 用 DC 28nm；未見程式碼釋出 |
| Prosperity, HPCA 2025（SNN product sparsity） | Chiyue Wei | 加速器 | 自寫 cycle-accurate 模擬器，GitHub dubcyfor3/Prosperity（MIT） |
| Phi, ISCA 2025（SNN 階層稀疏） | Chiyue Wei | 加速器 | 自寫模擬器 |
| Transitive Array, ISCA 2025（GEMM 結果重用） | Cong Guo | 加速器 | 自寫模擬器；未見程式碼 |
| Focus, HPCA 2026（VLM） | Chiyue Wei | 加速器 | — |
| EVA, ISCA 2026（LLM decoding 向量量化） | Bowen Duan | 加速器 | — |
| FractalCloud, HPCA 2026；FlashFPS, DAC 2026（點雲） | Yuzhe Fu | 加速器 | — |
| NP-CAM, HPCA 2026（DNA 分類，NoC 分割 CAM） | Benjamin Morris | 加速器 + NoC | — |

結論：只有 Ecco 是在改處理器（GPU）的記憶體階層，最接近 microarchitecture；其餘都是 domain-specific 加速器。

## 候選方向（討論中）

1. Ecco 照原樣縮小重現：Accel-Sim 上在 L2–HBM 路徑加壓縮（要問老師能不能不用 gem5）。
2. Ecco 的想法搬到 CPU：在 gem5 現有的壓縮快取框架（src/mem/cache/compressors，已有 BDI、FPC、C-Pack 等）
   加一個 Ecco 式壓縮器，跑 CPU 上的 LLM decode，跟內建壓縮器比；壓縮/解壓縮器另寫小 RTL 做 PPA。
3. 不用 CEI：經典 microarchitecture 論文（預取器、替換策略、分支預測），挑 gem5 沒內建的。

## 不限 CEI 的候選（10-29 查 gem5 stable 原始碼確認未內建）

- gem5 已內建替換策略：LRU/FIFO/LFU/MRU/Random/BIP/BRRIP/Dueling/SecondChance/SHiP/TreePLRU/WeightedLRU（無 Hawkeye、Mockingjay）
- gem5 已內建預取器：Stride/Tagged/AMPM/DCPT/IMP/ISB/Multi/PIF/SBOOE/SPP/SPPv2/SlimAMPM/STeMS/BOP（無 Berti、Bingo、Pythia）

1. Hawkeye 快取替換（Jain & Lin, ISCA 2016）：Belady OPT 模擬（OPTgen）+ PC 預測器；基準用 gem5 內建 LRU/BRRIP/SHiP；
   CRC2 有 ChampSim 參考碼可對照。硬體小（預測表、取樣集的 occupancy vector），好做 Verilog PPA。可延伸 Mockingjay（HPCA 2022）。
2. Berti L1D 預取器（Navarro-Torres et al., MICRO 2022）：每條指令的 local delta；基準用 gem5 內建 Stride/BOP/SPP；有 ChampSim 參考碼。
3. BLISS 記憶體排程（Subramanian et al., ICCD 2014）：在 gem5 MemCtrl 的 FR-FCFS 旁加黑名單，多核心公平性。

## 環境

- 課程 AWS instance：gem5 v23.0.0.1（X86 已編），SPEC CPU2017 與課程腳本 `spec_scripts`（10 個 speed 測項可跑）。
- 連線方式與私鑰在 `local/`（不進 git）。
- 課程的 `gem5_se.py` 是 MinorCPU＋兩層快取（L2 256KB），Hawkeye 需要 O3CPU＋三層（2MB LLC）設定。

## 學習資料

- `Learning/01_learning_order.md`：剛接手的人從這裡開始，照五個步驟學。
- `Learning/02_hawkeye_paper_vs_crc2.md`：論文和作者 CRC2 程式碼的差異，以及我們照哪個做。

## 期末報告

- `FinalReport/ECE552_Final_Report.tex`（IEEEtran conference、11pt、1 吋邊界，照課程規定 4–8 頁，目前 8 頁含參考文獻），用 tectonic 編譯。
- `FinalReport/fig/make_figs.py`：從 `results/06_all_policies.csv` 產生 Fig. 2（2 MB 各策略的 miss 減少與 IPC），需要 matplotlib。

## Proposal

- `Proposal/ECE552_Hawkeye_Proposal.tex`（IEEEtran，照老師 98 分範例 Cyclone proposal 的章節），正文 2 頁＋參考文獻第 3 頁。

## gem5 設定與腳本（`gem5/`）

- `gem5/configs/hk_se.py`：O3CPU＋三層快取（L1 32KB 4-way、L2 256KB 8-way、LLC 2MB 16-way，照 Hawkeye 原文 Table 2），
  `--rp` 選 LLC 替換策略（LRU、Random、SRRIP、BRRIP、DRRIP、SHiP）。
  `--fast-forward` 先用 atomic CPU 跑過初始化（快取照樣被存取），再切到 O3CPU；`--warmup`／`--measure` 指令數（暖身後清零統計）。
  DRRIP 的 set dueling 參數依 LLC 大小自動計算（每個策略 32 個 dueling set）。
- `gem5/scripts/build_spec.sh <bench>...`：照課程腳本的方式編 SPEC 執行檔（gcc_s 的執行檔叫 sgcc）。
- `gem5/scripts/run_all_spec.sh [ff] [warmup] [measure] [tag]`：6 個測項 × 6 種策略，同時跑 7 組。
- `tools/collect_stats.py <out> <tag>`：整理 LLC MPKI、IPC、相對 LRU 的 miss 減少與加速比。
- `gem5/scripts/run_spec.sh <bench> <policy> [fast_forward] [warmup] [measure]`：在 EC2 上跑一個 SPEC2017 測項，輸出到 `~/hawkeye/out/<bench>/<policy>[_$TAG]/`。`LLC_SIZE=1MB` 改 LLC 大小；`DEBUG=<flag>` 另存 `trace.txt.gz`（有 fast-forward 時從 fast-forward 結束才開始記）。
- 10-29 實測：mcf 在 O3CPU 上約每秒 25 萬條指令，6000 萬條約 5 分鐘，記憶體約 115 MB（可同時跑 7 組）。只暖身 1000 萬條時 LLC miss 率 97.6%，還在初始化階段，所以要 fast-forward。
- EC2 上的路徑：`~/hawkeye/configs`、`~/hawkeye/scripts`（從這裡 scp 上去）。

## Hawkeye 實作（`gem5/src/mem/cache/replacement_policies/hawkeye_rp.*`）

- `gem5/install_hawkeye.py <gem5 目錄>`：把 Hawkeye 複製進 gem5、註冊 `HawkeyeRP` 與 debug flag `Hawkeye`，之後 `scons build/X86/gem5.opt`。
- 設定檔 `--rp=Hawkeye` 會自動依 LLC 大小設定 set 數、OPTgen 長度（8×ways）與容量（ways − 2）。

## Mockingjay 實作（`gem5/src/mem/cache/replacement_policies/mockingjay_rp.*`，Endong 11-12）

- `gem5/install_mockingjay.py <gem5 目錄>`：先跑 `install_hawkeye.py`（含兩個策略共用的 gem5 修正），再跑這支註冊 `MockingjayRP` 與 debug flag `Mockingjay`。
- `--rp=Mockingjay` 依 LLC 大小推出所有參數（同 ChampSim 版與參考模型）；`--rp=MockingjayI` 是指令行以 ETR 0 插入、不進 sampled cache 的變體。
- 驗證、結果與審查：`results/06_mockingjay_gem5.md`；原始表格與每次 run 的 stats 在 `results/mockingjay/`。

## 參考模型（`tools/hawkeye_ref.py`）

- `python3 tools/hawkeye_ref.py demo`：一個 3-way set 反覆存取 A B C D，並排印出 LRU、Belady OPT、OPTgen 的每一步（教學用）。
- `python3 tools/hawkeye_ref.py check <gem5 log>`：讀 `--debug-flags=Hawkeye` 的 gem5 輸出，用 Python 重算 OPTgen 並逐筆比對標籤，另外算同一串 LLC 存取在 LRU 與 Belady OPT 下的 miss 率。
- `python3 tools/mockingjay_ref.py check <gem5 log(.gz)>`：讀 `--debug-flags=Mockingjay` 的輸出，用 gem5 的存取順序驅動模型，逐筆比對每個 victim 與 ETR。
- `python3 tools/combine_results.py`：把各次 SPEC 結果合併成 `results/06_all_policies.csv`（三種 LLC 大小 × 所有策略）。
- `python3 tools/hawkeye_ref.py replay <gem5 log(.gz)> [--inst-friendly]`：用 gem5 的事件順序（demand、寫回、CleanEvict、invalidate、victim）驅動整個 Hawkeye 模型，逐筆比對 OPTgen 標籤、計數器、預測、RRPV 與 victim。`--inst-friendly` 對應 HawkeyeI。
- `python3 tools/spec_trace.py mockingjay|hawkeye <run 目錄> [--sets N]`：SPEC LLC trace 的離線分析（Mockingjay 真正 bypass 與不 bypass、LRU、OPT 的 miss，以及多出的 miss 是怎麼被淘汰的；Hawkeye 的預測和 OPT 比對）。1 MB 用 `--sets 1024`，4 MB 用 `--sets 4096`。
- `python3 tools/collect_micro.py 6:<dir> 20:<dir> --csv <file>`：把微基準各輪數、各策略的 stats 整理成一個 CSV。

## 微基準（`tools/microbench/`）

- `llc_patterns.c`：`fit`（1 MB，放得下）、`thrash`（3 MB，LRU 全 miss）、`mix`（1 MB 重用陣列＋24 MB 串流），每種印 checksum 供比對程式結果。
- `run_micro.sh`：在 EC2 上用六種策略各跑三種模式，輸出到 `~/hawkeye/micro/<pattern>/<policy>/`。`PASSES=20` 改輪數（輸出到 `micro_p20/`），`DEBUG=Mockingjay` 另存 debug trace。

## 期末補跑（`gem5/scripts/run_final.sh`，11-17）

- 一次跑完期末前要補的實驗：6 輪微基準加 trace、SPEC 從頭 3000 萬條加 trace、SPEC 正式設定加 LLC trace（`--trace-after-ff`，fast-forward 結束才開始記）、20 輪微基準九種策略。完成的工作會跳過。
- 結果與分析：`results/07_final_runs.md`。

## 進度紀錄

- 10-29：hk_se.py 支援 fast-forward；mcf LRU 跳過 10 億條後 LLC miss 率 56%（MPKI 27），跳過 30 億條後 51%（MPKI 14）；atomic 約每秒 100 萬條。
- 10-29：Hawkeye 編進 gem5（重編 4 分鐘），hello world 通過；`noPCAccesses = 0`，確認 PC 有傳到 LLC（M1 完成）。
- 10-30：微基準三種模式 × 六種策略全部符合預期，checksum 一致；OPTgen 9222 筆判斷與 Python 參考模型 0 不一致。詳見 `results/01_microbench_validation.md`。
- 10-30：SPEC 測項選 mcf、omnetpp、xalancbmk、cactuBSSN、deepsjeng、xz。gcc 在 gem5 SE 模式下報 `/usr/include: not a directory` 而提早結束（系統呼叫模擬問題，同課程 README 說的 lbm），先排除。
- 10-30 00:13 UTC：開始正式實驗（fast-forward 10 億、暖身 5000 萬、量測 2 億，36 組），預估約 3 小時。
- 10-31～11-04：2 MB 主實驗與 HawkeyeR／A／I 分析，詳見 `results/02_spec_main.md`。Hawkeye 在 gem5 輸給 LRU 的主因是指令抓取的行被預測為 averse，HawkeyeI（指令行一律 friendly）可修正。
- 11-06：硬體成本估算（`results/03_hawkeye_storage.md`）；LLC 1 MB／4 MB 掃描 42 組全部完成（`results/04_llc_sweep.md`）。
- 11-10：Mockingjay 參考模型 `tools/mockingjay_ref.py`（硬體成本 31.91 KB 與論文相同、微基準預期值、gem5 介面做法），詳見 `results/05_mockingjay_ref.md`；status report 在 `StatusReport/`（IEEEtran compsoc，`fig/make_figs.py` 產生 Fig. 2）。
- 11-11：status report 定稿，併入組員的修改（用詞不絕對、Mockingjay 結果標明來自模型、PC 說明、分工寫各人已完成的部分）。
- 11-12（Endong，`mockingjay` 分支）：Mockingjay gem5 實作、`check` 在三個微基準 0 不一致、微基準 6／20 輪、SPEC 2 MB 六個測項＋1／4 MB 三個測項（含 MockingjayI）。
- 11-14：審查後快轉合併進 main；統整所有策略的結果（`results/06_mockingjay_gem5.md`、`06_all_policies.csv`）。
- 11-17：期末前的實驗全部補齊（`run_final.sh`），詳見 `results/07_final_runs.md`。
  - Hawkeye 逐筆比對（OPTgen 標籤、計數器、預測、RRPV、victim）在三個微基準與 gcc、omnetpp 上 0 不一致。
  - Mockingjay 在 SPEC 上也 0 不一致；Endong 的結果在另一台 EC2 逐格重現。
  - 九種策略的 20 輪微基準（`results/07_micro.csv`）。
  - SPEC LLC trace 離線分析：不能 bypass 的代價（只有 mcf 4 MB 明顯，4.7%）、xalancbmk 4 MB 的損失、Hawkeye 與 Mockingjay 在 omnetpp 的損失。
- 11-18：期末報告初稿 `FinalReport/`（8 頁）。
- 12-02：報告加上「What we reused and what we built」一段（老師要求分清開源碼與自己的工作），仍 8 頁。
- 12-03：期末簡報（10 頁，非技術聽眾）原始檔與講稿放進 `Presentation/`。
- 12-05：報告依老師的簡報意見與 status report 批註修改，仍 8 頁。
  - VIII-A 重寫並加 Table IV（LRU、OPT、first use），解釋 omnetpp 為何沒有改善空間。
  - Methodology 加指標定義與資料來源；Table III 補 gcc、xz、deepsjeng 與 LRU IPC；參考文獻加本 repo。
  - Background、Implementation、Fig. 2、Table II／III 標明 baseline 是 gem5 內建、未修改。
  - 修正三處說法：IPC 變化不超過 1.5% 只在 2 MB 成立；xalancbmk 的 MPKI 雖低於 1 但 OPT 仍可少 55%；mcf 1 MB 時 SHiP 勝過 Hawkeye 的 miss 減少與 Mockingjay 的 IPC。
  - 文字精簡（依 blader/humanizer 的方法），Fig. 2 高度 3.6 → 2.6 吋、Fig. 1 列距縮小。
- 12-06：合併組員的修正並依 repo 核對全文，仍 8 頁。
  - 採用組員的數據修正（存取差距 < 0.4%、mix 每輪 4 MB、xalancbmk 4 MB 的過期比例、bypass 排名只限 mcf 與 xalancbmk 等）與分工。
  - 刪掉 repo 沒有的 OPT 極限值（1/3、8/9）；Hawkeye 的 writeback 寫明「不訓練」照 CRC2、「插入成 averse」是我們的做法。
  - 開頭與 caption 標明哪些來自論文、哪些是 gem5 內建、哪些是我們做的；第 III 節改名 The Two Policies as Published。
  - 新增 `tools/report_numbers.py` 與 `results/08_report_numbers.md`（幾何平均 IPC、82%、0.4% 等推算數字）。
  - 晚上依組員的檢查再修：Methodology 寫明差值與估計值用未四捨五入的數字算（thrash 20 輪的差距 3.41 寫 3.4、Table VI omnetpp −10.30% 寫 −10.3%）；Table I 註明各策略是分開的 gem5 run，所以 access 數略有不同（Hawkeye 與 Mockingjay 三個微基準差 7）；微基準與 OPT 的差距改寫成精確值（4.1／4.5 與 1.0／0.3 個百分點，OPT 用 `tools/mockingjay_ref.py` 重算）。這些數字也加進 `tools/report_numbers.py`。
  - 依老師要求照 status report 的方向，在 Division of Labor 加 Table VII（status report 五個里程碑、預定週次、Hawkeye／Mockingjay 的最終狀態，只寫週次）。為維持 8 頁，摘要、Introduction、Methodology、Section VIII 與 Table I／II／III／V／VI 的 caption 刪了一些字；所有數字、圖與參考文獻不變（逐一比對過）。
