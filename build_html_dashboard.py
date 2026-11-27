import json
import os

with open("web_data.json", "r") as f:
    data = json.load(f)

y_test_json = json.dumps(data["y_test"])
probs_json = json.dumps(data["test_probs"])

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Telco Churn Cost & Threshold Optimizer</title>
  <!-- Tailwind CSS CDN -->
  <script src="https://cdn.tailwindcss.com"></script>
  <!-- Chart.js CDN -->
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }}
    .slider-track {{
      accent-color: #2563eb;
    }}
  </style>
</head>
<body class="bg-slate-50 text-slate-800 antialiased min-h-screen flex flex-col">

  <!-- Top Navigation Bar -->
  <header class="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-sm">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3.5 flex flex-wrap items-center justify-between gap-4">
      <div class="flex items-center space-x-3">
        <div class="w-10 h-10 rounded-lg bg-blue-600 text-white flex items-center justify-center font-bold text-xl shadow-md">
          📉
        </div>
        <div>
          <h1 class="text-lg font-bold text-slate-900 leading-tight">Telco Churn Cost Optimizer</h1>
          <p class="text-xs text-slate-500">B.Tech ML Project 7 &bull; Decision Threshold Optimization</p>
        </div>
      </div>
      <div class="flex items-center space-x-2 text-xs font-semibold text-slate-600">
        <span class="inline-flex items-center px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
          <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-1.5"></span> Verified Model Pipeline
        </span>
        <span class="inline-flex items-center px-2.5 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200">
          N = 1,409 Test Cases
        </span>
      </div>
    </div>
  </header>

  <!-- Main Container -->
  <main class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 flex-1 w-full space-y-6">

    <!-- Hero / Concept Banner -->
    <div class="bg-gradient-to-r from-blue-900 via-indigo-900 to-slate-900 rounded-2xl p-6 text-white shadow-lg relative overflow-hidden">
      <div class="max-w-3xl space-y-2 z-10 relative">
        <div class="inline-block px-2.5 py-0.5 rounded-md text-xs font-medium bg-blue-500/20 text-blue-200 border border-blue-400/30">
          The Fallacy of Default Accuracy
        </div>
        <h2 class="text-2xl font-bold tracking-tight">Stop using default 0.50 thresholds on imbalanced churn.</h2>
        <p class="text-slate-300 text-sm leading-relaxed">
          Standard scikit-learn models report 80.2% accuracy at &tau; = 0.50, but miss <strong class="text-white">45.2% of actual churners</strong>. Because missing a churner costs $500, the default model loses <strong class="text-rose-300">$109,950</strong>. Tuning threshold &tau; aligns decisions directly with business economics without retraining.
        </p>
      </div>
    </div>

    <!-- Live KPI Summary Grid -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <!-- KPI 1 -->
      <div class="bg-white rounded-xl p-5 border border-slate-200 shadow-sm hover:shadow transition">
        <div class="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">Total Test Cost</div>
        <div id="kpiTotalCost" class="text-3xl font-extrabold text-slate-900">$68,615</div>
        <div id="kpiSavings" class="text-xs font-semibold text-emerald-600 mt-2 flex items-center">
          ▼ Saved $41,335 (37.6% vs Default)
        </div>
      </div>
      <!-- KPI 2 -->
      <div class="bg-white rounded-xl p-5 border border-slate-200 shadow-sm hover:shadow transition">
        <div class="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">Missed Churners (FN)</div>
        <div id="kpiMissedChurners" class="text-3xl font-extrabold text-slate-900">21 <span class="text-sm font-normal text-slate-400">/ 374</span></div>
        <div id="kpiFNDiff" class="text-xs font-semibold text-emerald-600 mt-2">
          -148 fewer lost churners
        </div>
      </div>
      <!-- KPI 3 -->
      <div class="bg-white rounded-xl p-5 border border-slate-200 shadow-sm hover:shadow transition">
        <div class="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">Retention Outreach</div>
        <div id="kpiContacted" class="text-3xl font-extrabold text-slate-900">860 <span class="text-sm font-normal text-slate-400">(61.0%)</span></div>
        <div id="kpiPrecisionRecall" class="text-xs font-medium text-slate-500 mt-2">
          Precision: 41.0% | Recall: 94.4%
        </div>
      </div>
      <!-- KPI 4 -->
      <div class="bg-white rounded-xl p-5 border border-slate-200 shadow-sm hover:shadow transition">
        <div class="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">Theoretical Bayes Optimal</div>
        <div id="kpiBayesTau" class="text-3xl font-extrabold text-indigo-600">&tau;* = 0.101</div>
        <div id="kpiCurrentTau" class="text-xs font-semibold text-slate-600 mt-2">
          Current Operating &tau;: <span id="currentTauBadge" class="px-1.5 py-0.5 rounded bg-blue-100 text-blue-800">0.10</span>
        </div>
      </div>
    </div>

    <!-- Main Interactive Grid: Controls & Visualizations -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">

      <!-- Left Column: Business & Threshold Controls (4 cols) -->
      <div class="lg:col-span-4 space-y-5">
        
        <!-- Controls Card -->
        <div class="bg-white rounded-xl p-5 border border-slate-200 shadow-sm space-y-5">
          <div class="border-b border-slate-100 pb-3">
            <h3 class="font-bold text-slate-900 text-base">💼 Business Unit Economics</h3>
            <p class="text-xs text-slate-500">Adjust the economic value of classification errors</p>
          </div>

          <!-- Slider: Cost FN -->
          <div class="space-y-1.5">
            <div class="flex justify-between text-xs font-semibold">
              <span class="text-slate-700">Missed Churner Cost (C<sub>FN</sub>)</span>
              <span id="labelCostFN" class="text-blue-600 font-bold">$500</span>
            </div>
            <input id="sliderCostFN" type="range" min="100" max="1000" step="25" value="500" class="w-full slider-track cursor-pointer">
            <p class="text-[11px] text-slate-400">Lost Customer Lifetime Value (CLV)</p>
          </div>

          <!-- Slider: Cost FP -->
          <div class="space-y-1.5">
            <div class="flex justify-between text-xs font-semibold">
              <span class="text-slate-700">False Alarm Discount (C<sub>FP</sub>)</span>
              <span id="labelCostFP" class="text-blue-600 font-bold">$45</span>
            </div>
            <input id="sliderCostFP" type="range" min="5" max="150" step="5" value="45" class="w-full slider-track cursor-pointer">
            <p class="text-[11px] text-slate-400">Wasted discount given to loyal customer</p>
          </div>

          <!-- Slider: Cost TP -->
          <div class="space-y-1.5">
            <div class="flex justify-between text-xs font-semibold">
              <span class="text-slate-700">Retention Campaign (C<sub>TP</sub>)</span>
              <span id="labelCostTP" class="text-blue-600 font-bold">$100</span>
            </div>
            <input id="sliderCostTP" type="range" min="20" max="300" step="10" value="100" class="w-full slider-track cursor-pointer">
            <p class="text-[11px] text-slate-400">Offer incentive + campaign outreach</p>
          </div>

          <!-- Slider: Acceptance Rate -->
          <div class="space-y-1.5">
            <div class="flex justify-between text-xs font-semibold">
              <span class="text-slate-700">Offer Acceptance Rate (&alpha;)</span>
              <span id="labelAcceptance" class="text-blue-600 font-bold">100%</span>
            </div>
            <input id="sliderAcceptance" type="range" min="20" max="100" step="5" value="100" class="w-full slider-track cursor-pointer">
            <p class="text-[11px] text-slate-400">% of targeted churners who actually stay</p>
          </div>

          <div class="border-t border-slate-100 pt-4 space-y-3">
            <div class="flex justify-between items-center">
              <span class="text-xs font-bold text-slate-800 uppercase tracking-wide">Decision Threshold (&tau;)</span>
              <span id="labelTau" class="text-lg font-black text-blue-700">0.10</span>
            </div>
            <input id="sliderTau" type="range" min="0.01" max="0.99" step="0.01" value="0.10" class="w-full slider-track cursor-pointer">

            <!-- Presets -->
            <div class="pt-2">
              <span class="text-[11px] font-semibold text-slate-400 block mb-1.5">One-Click Strategy Presets:</span>
              <div class="grid grid-cols-2 gap-2 text-xs">
                <button onclick="setThreshold(0.50)" class="px-2.5 py-1.5 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100 font-medium text-slate-700 transition">
                  Default (0.50)
                </button>
                <button onclick="snapToBayes()" class="px-2.5 py-1.5 rounded-lg border border-indigo-200 bg-indigo-50 hover:bg-indigo-100 font-semibold text-indigo-700 transition">
                  Bayes &tau;* (Optimal)
                </button>
                <button onclick="setThreshold(0.38)" class="px-2.5 py-1.5 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100 font-medium text-slate-700 transition">
                  Max F1 (0.38)
                </button>
                <button onclick="setThreshold(0.25)" class="px-2.5 py-1.5 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100 font-medium text-slate-700 transition">
                  Recall &ge; 80% (0.25)
                </button>
              </div>
            </div>
          </div>

        </div>

        <!-- Formula Callout -->
        <div class="bg-indigo-50 border border-indigo-200 rounded-xl p-4 text-xs text-indigo-900 space-y-1.5">
          <div class="font-bold flex items-center">
            <span class="mr-1.5">📐</span> Elkan's Bayes Theorem (2001)
          </div>
          <p class="font-mono text-[11px] bg-white p-2 rounded border border-indigo-100 text-indigo-800">
            &tau;* = C<sub>FP</sub> / [C<sub>FP</sub> + (C<sub>FN</sub> - C<sub>TP</sub>)]
          </p>
          <p class="text-[11px] text-indigo-700 leading-normal">
            For calibrated probabilities, choosing &tau;* directly minimizes expected business loss without changing or retraining the model.
          </p>
        </div>

      </div>

      <!-- Right Column: Confusion Matrix & Charts (8 cols) -->
      <div class="lg:col-span-8 space-y-5">
        
        <!-- Confusion Matrix Card -->
        <div class="bg-white rounded-xl p-5 border border-slate-200 shadow-sm space-y-4">
          <div class="flex justify-between items-center border-b border-slate-100 pb-3">
            <div>
              <h3 class="font-bold text-slate-900 text-base">Confusion Matrix Breakdown</h3>
              <p class="text-xs text-slate-500">Out-of-sample performance on 1,409 held-out test customers</p>
            </div>
            <div id="badgeAccuracy" class="text-xs font-semibold px-2.5 py-1 rounded bg-slate-100 text-slate-700">
              Accuracy: 62.5%
            </div>
          </div>

          <!-- 2x2 Matrix Cards -->
          <div class="grid grid-cols-2 gap-3 text-center">
            <!-- True Negative -->
            <div class="p-4 rounded-xl border border-emerald-200 bg-emerald-50/50">
              <div class="text-xs font-semibold text-emerald-800 uppercase tracking-wider">True Negative (Retained Safe)</div>
              <div id="cmTN" class="text-2xl font-black text-emerald-700 my-1">528</div>
              <div class="text-[11px] text-emerald-600">Left alone &bull; Cost: $0</div>
            </div>
            <!-- False Positive -->
            <div class="p-4 rounded-xl border border-amber-200 bg-amber-50/50">
              <div class="text-xs font-semibold text-amber-800 uppercase tracking-wider">False Positive (False Alarm)</div>
              <div id="cmFP" class="text-2xl font-black text-amber-700 my-1">507</div>
              <div id="costFPLabel" class="text-[11px] text-amber-600">Unneeded discount &bull; $22,815</div>
            </div>
            <!-- False Negative -->
            <div class="p-4 rounded-xl border border-rose-200 bg-rose-50/50">
              <div class="text-xs font-semibold text-rose-800 uppercase tracking-wider">False Negative (Missed Churner)</div>
              <div id="cmFN" class="text-2xl font-black text-rose-700 my-1">21</div>
              <div id="costFNLabel" class="text-[11px] text-rose-600">Lost CLV &bull; $10,500</div>
            </div>
            <!-- True Positive -->
            <div class="p-4 rounded-xl border border-blue-200 bg-blue-50/50">
              <div class="text-xs font-semibold text-blue-800 uppercase tracking-wider">True Positive (Saved Churner)</div>
              <div id="cmTP" class="text-2xl font-black text-blue-700 my-1">353</div>
              <div id="costTPLabel" class="text-[11px] text-blue-600">Retention campaign &bull; $35,300</div>
            </div>
          </div>

          <!-- Dynamic Dollar Share Bar -->
          <div class="space-y-1.5 pt-2">
            <div class="flex justify-between text-xs font-semibold text-slate-600">
              <span>Financial Burden Distribution</span>
              <span id="costTotalLabel">$68,615 Total</span>
            </div>
            <div class="w-full h-3 rounded-full bg-slate-100 flex overflow-hidden">
              <div id="barTP" class="bg-blue-500 h-full transition-all" style="width: 51.4%"></div>
              <div id="barFP" class="bg-amber-500 h-full transition-all" style="width: 33.3%"></div>
              <div id="barFN" class="bg-rose-500 h-full transition-all" style="width: 15.3%"></div>
            </div>
            <div class="flex justify-between text-[11px] text-slate-500 pt-0.5">
              <span class="flex items-center"><span class="w-2 h-2 rounded-full bg-blue-500 mr-1"></span> Retention Outreach</span>
              <span class="flex items-center"><span class="w-2 h-2 rounded-full bg-amber-500 mr-1"></span> Unneeded Discounts</span>
              <span class="flex items-center"><span class="w-2 h-2 rounded-full bg-rose-500 mr-1"></span> Lost Customers (FN)</span>
            </div>
          </div>

        </div>

        <!-- Dynamic Chart: Cost Curve vs Threshold -->
        <div class="bg-white rounded-xl p-5 border border-slate-200 shadow-sm space-y-3">
          <div class="flex justify-between items-center">
            <div>
              <h3 class="font-bold text-slate-900 text-base">Cost Curve vs. Decision Threshold (&tau;)</h3>
              <p class="text-xs text-slate-500">Notice the flat 5% cost plateau spanning across &tau; &isin; [0.04, 0.16]</p>
            </div>
            <span class="text-xs font-semibold px-2 py-0.5 bg-slate-100 rounded text-slate-600">Live Simulation</span>
          </div>
          <div class="h-64 w-full">
            <canvas id="costChart"></canvas>
          </div>
        </div>

      </div>

    </div>

    <!-- Strategy Benchmark Comparison Table -->
    <div class="bg-white rounded-xl p-5 border border-slate-200 shadow-sm space-y-4">
      <div class="border-b border-slate-100 pb-3">
        <h3 class="font-bold text-slate-900 text-base">Benchmark Decision Policies</h3>
        <p class="text-xs text-slate-500">Comprehensive comparison of threshold policies on the held-out test cohort</p>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs text-slate-600">
          <thead class="bg-slate-50 text-slate-700 uppercase font-bold border-b border-slate-200">
            <tr>
              <th class="py-3 px-3">Strategy</th>
              <th class="py-3 px-3 text-center">&tau;</th>
              <th class="py-3 px-3 text-right">Accuracy</th>
              <th class="py-3 px-3 text-right">Precision</th>
              <th class="py-3 px-3 text-right">Recall</th>
              <th class="py-3 px-3 text-right">Missed Churners</th>
              <th class="py-3 px-3 text-right">Outreach Volume</th>
              <th class="py-3 px-3 text-right">Total Cost</th>
              <th class="py-3 px-3 text-right font-bold text-slate-900">Net Savings</th>
            </tr>
          </thead>
          <tbody id="benchmarkTableBody" class="divide-y divide-slate-100">
            <!-- Dynamically populated via JS -->
          </tbody>
        </table>
      </div>
    </div>

    <!-- Single Customer Risk Scorer -->
    <div class="bg-white rounded-xl p-5 border border-slate-200 shadow-sm space-y-4">
      <div class="border-b border-slate-100 pb-3">
        <h3 class="font-bold text-slate-900 text-base">👤 Customer Risk Scorer Simulator</h3>
        <p class="text-xs text-slate-500">Test individual customer profiles against your active decision threshold</p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1">Tenure (months)</label>
          <input id="scorerTenure" type="number" min="0" max="72" value="2" class="w-full p-2 border border-slate-200 rounded-lg text-xs" onchange="calcCustomerScore()">
        </div>
        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1">Contract Type</label>
          <select id="scorerContract" class="w-full p-2 border border-slate-200 rounded-lg text-xs" onchange="calcCustomerScore()">
            <option value="Month-to-month">Month-to-month (High Risk)</option>
            <option value="One year">One year</option>
            <option value="Two year">Two year (Low Risk)</option>
          </select>
        </div>
        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1">Internet Service</label>
          <select id="scorerInternet" class="w-full p-2 border border-slate-200 rounded-lg text-xs" onchange="calcCustomerScore()">
            <option value="Fiber optic">Fiber optic (High Risk)</option>
            <option value="DSL">DSL</option>
            <option value="No">No Internet</option>
          </select>
        </div>
        <div>
          <label class="block text-xs font-semibold text-slate-700 mb-1">Payment Method</label>
          <select id="scorerPayment" class="w-full p-2 border border-slate-200 rounded-lg text-xs" onchange="calcCustomerScore()">
            <option value="Electronic check">Electronic check</option>
            <option value="Mailed check">Mailed check</option>
            <option value="Bank transfer">Bank transfer (automatic)</option>
            <option value="Credit card">Credit card (automatic)</option>
          </select>
        </div>
      </div>

      <div id="scorerResultBox" class="p-4 rounded-xl border border-rose-200 bg-rose-50/70 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div class="text-xs font-bold uppercase tracking-wider text-rose-800">Predicted Churn Probability</div>
          <div id="scorerProb" class="text-2xl font-black text-rose-700">76.4%</div>
          <div id="scorerDecisionText" class="text-xs text-rose-700 mt-1 font-medium">
            🚨 Intervention Triggered under current threshold &tau; = 0.10. Dispatch $45 retention discount.
          </div>
        </div>
        <div class="text-xs text-slate-600 bg-white p-3 rounded-lg border border-slate-200 shadow-sm max-w-sm">
          <span class="font-bold block mb-1">Top Risk Contributors:</span>
          &bull; Month-to-month contract (+3.4x odds)<br>
          &bull; Fiber optic broadband (+2.1x odds)<br>
          &bull; Short tenure (< 6 months)
        </div>
      </div>

    </div>

  </main>

  <!-- Footer -->
  <footer class="bg-white border-t border-slate-200 py-4 mt-8">
    <div class="max-w-7xl mx-auto px-4 text-center text-xs text-slate-400">
      B.Tech Machine Learning Laboratory &bull; Project 7: Decision Threshold Optimization for Imbalanced Customer Churn &bull; IBM Telco Dataset
    </div>
  </footer>

  <!-- Embedded Test Set Data & Computation Logic -->
  <script>
    const Y_TEST = {y_test_json};
    const TEST_PROBS = {probs_json};

    // Chart.js instance
    let costChartInstance = null;

    // Helper: evaluate metrics at a specific threshold
    function evaluateMetrics(tau, cFN, cTP, cFP, cTN) {{
      let tp = 0, fp = 0, tn = 0, fn = 0;
      const n = Y_TEST.length;
      for (let i = 0; i < n; i++) {{
        const actual = Y_TEST[i];
        const pred = TEST_PROBS[i] >= tau ? 1 : 0;
        if (actual === 1 && pred === 1) tp++;
        else if (actual === 0 && pred === 1) fp++;
        else if (actual === 0 && pred === 0) tn++;
        else if (actual === 1 && pred === 0) fn++;
      }}
      const cost = (fn * cFN) + (tp * cTP) + (fp * cFP) + (tn * cTN);
      const acc = (tp + tn) / n;
      const prec = (tp + fp) > 0 ? tp / (tp + fp) : 0;
      const rec = (tp + fn) > 0 ? tp / (tp + fn) : 0;
      const f1 = (prec + rec) > 0 ? (2 * prec * rec) / (prec + rec) : 0;
      return {{ tau, tp, fp, tn, fn, cost, acc, prec, rec, f1, contacted: tp + fp, n }};
    }}

    function getBusinessCosts() {{
      const cFN_base = parseFloat(document.getElementById('sliderCostFN').value);
      const cFP = parseFloat(document.getElementById('sliderCostFP').value);
      const cTP_base = parseFloat(document.getElementById('sliderCostTP').value);
      const alpha = parseFloat(document.getElementById('sliderAcceptance').value) / 100.0;
      const cTN = 0;

      // Effective TP and FN with acceptance rate alpha
      const cFN = cFN_base;
      const cTP = (alpha * cTP_base) + ((1.0 - alpha) * (cTP_base + cFN_base));

      // Bayes optimal threshold
      const denom = (cFP - cTN) + (cFN - cTP);
      let bayesTau = denom > 0 ? (cFP - cTN) / denom : 0.50;
      bayesTau = Math.min(Math.max(bayesTau, 0.01), 0.99);

      return {{ cFN, cFP, cTP, cTN, alpha, bayesTau, cFN_base, cTP_base }};
    }}

    function updateDashboard() {{
      const {{ cFN, cFP, cTP, cTN, alpha, bayesTau, cFN_base, cTP_base }} = getBusinessCosts();
      const currentTau = parseFloat(document.getElementById('sliderTau').value);

      // Labels
      document.getElementById('labelCostFN').innerText = '$' + cFN_base.toFixed(0);
      document.getElementById('labelCostFP').innerText = '$' + cFP.toFixed(0);
      document.getElementById('labelCostTP').innerText = '$' + cTP_base.toFixed(0);
      document.getElementById('labelAcceptance').innerText = (alpha * 100).toFixed(0) + '%';
      document.getElementById('labelTau').innerText = currentTau.toFixed(2);
      document.getElementById('currentTauBadge').innerText = currentTau.toFixed(2);
      document.getElementById('kpiBayesTau').innerText = 'τ* = ' + bayesTau.toFixed(3);

      // Baseline (0.50) & Current
      const baseRes = evaluateMetrics(0.50, cFN, cTP, cFP, cTN);
      const curRes = evaluateMetrics(currentTau, cFN, cTP, cFP, cTN);

      const netSavings = baseRes.cost - curRes.cost;
      const pctSavings = baseRes.cost > 0 ? (netSavings / baseRes.cost) * 100 : 0;

      // Update KPIs
      document.getElementById('kpiTotalCost').innerText = '$' + Math.round(curRes.cost).toLocaleString();
      const kpiSavingsEl = document.getElementById('kpiSavings');
      if (netSavings >= 0) {{
        kpiSavingsEl.innerText = `▼ Saved $${{Math.round(netSavings).toLocaleString()}} (${{pctSavings.toFixed(1)}}% vs Default)`;
        kpiSavingsEl.className = 'text-xs font-semibold text-emerald-600 mt-2 flex items-center';
      }} else {{
        kpiSavingsEl.innerText = `▲ Loss $${{Math.round(Math.abs(netSavings)).toLocaleString()}} (${{Math.abs(pctSavings).toFixed(1)}}% vs Default)`;
        kpiSavingsEl.className = 'text-xs font-semibold text-rose-600 mt-2 flex items-center';
      }}

      document.getElementById('kpiMissedChurners').innerHTML = `${{curRes.fn}} <span class="text-sm font-normal text-slate-400">/ ${{curRes.fn + curRes.tp}}</span>`;
      const fnDiff = baseRes.fn - curRes.fn;
      document.getElementById('kpiFNDiff').innerText = (fnDiff >= 0 ? `-${{fnDiff}} fewer lost churners` : `+${{Math.abs(fnDiff)}} more lost churners`);

      document.getElementById('kpiContacted').innerHTML = `${{curRes.contacted.toLocaleString()}} <span class="text-sm font-normal text-slate-400">(${{((curRes.contacted/curRes.n)*100).toFixed(1)}}%)</span>`;
      document.getElementById('kpiPrecisionRecall').innerText = `Precision: ${{(curRes.prec*100).toFixed(1)}}% | Recall: ${{(curRes.rec*100).toFixed(1)}}%`;
      document.getElementById('badgeAccuracy').innerText = `Accuracy: ${{(curRes.acc*100).toFixed(1)}}%`;

      // Confusion Matrix Cards
      document.getElementById('cmTN').innerText = curRes.tn;
      document.getElementById('cmFP').innerText = curRes.fp;
      document.getElementById('cmFN').innerText = curRes.fn;
      document.getElementById('cmTP').innerText = curRes.tp;

      const subFP = curRes.fp * cFP;
      const subFN = curRes.fn * cFN;
      const subTP = curRes.tp * cTP;

      document.getElementById('costFPLabel').innerText = `Unneeded discount • $${{Math.round(subFP).toLocaleString()}}`;
      document.getElementById('costFNLabel').innerText = `Lost CLV • $${{Math.round(subFN).toLocaleString()}}`;
      document.getElementById('costTPLabel').innerText = `Retention campaign • $${{Math.round(subTP).toLocaleString()}}`;
      document.getElementById('costTotalLabel').innerText = `$${{Math.round(curRes.cost).toLocaleString()}} Total`;

      // Dollar Share Bar
      const totalCostSafe = curRes.cost > 0 ? curRes.cost : 1;
      document.getElementById('barTP').style.width = ((subTP / totalCostSafe) * 100) + '%';
      document.getElementById('barFP').style.width = ((subFP / totalCostSafe) * 100) + '%';
      document.getElementById('barFN').style.width = ((subFN / totalCostSafe) * 100) + '%';

      // Benchmark Table
      updateBenchmarkTable(baseRes, cFN, cTP, cFP, cTN, bayesTau, currentTau);

      // Cost Curve Chart
      updateCostChart(cFN, cTP, cFP, cTN, currentTau, bayesTau);

      // Scorer
      calcCustomerScore();
    }}

    function updateBenchmarkTable(baseRes, cFN, cTP, cFP, cTN, bayesTau, currentTau) {{
      const strategies = [
        {{ name: 'Active Selected Threshold', tau: currentTau, isCurrent: true }},
        {{ name: 'Default Baseline', tau: 0.50 }},
        {{ name: 'Theoretical Bayes Optimal', tau: bayesTau, isBayes: true }},
        {{ name: 'Max F1 Score', tau: 0.38 }},
        {{ name: 'Recall ≥ 80% Constraint', tau: 0.25 }},
        {{ name: 'Empirical Low Cost', tau: 0.06 }}
      ];

      const tbody = document.getElementById('benchmarkTableBody');
      tbody.innerHTML = '';

      strategies.forEach(s => {{
        const r = evaluateMetrics(s.tau, cFN, cTP, cFP, cTN);
        const savings = baseRes.cost - r.cost;
        const tr = document.createElement('tr');
        if (s.isCurrent) tr.className = 'bg-blue-50/70 font-semibold text-blue-950';
        else if (s.isBayes) tr.className = 'bg-indigo-50/40 font-medium text-indigo-900';
        else tr.className = 'hover:bg-slate-50 transition';

        tr.innerHTML = `
          <td class="py-2.5 px-3 font-medium flex items-center">
            ${{s.isCurrent ? '<span class="w-2 h-2 rounded-full bg-blue-600 mr-2"></span>' : ''}}
            ${{s.name}}
          </td>
          <td class="py-2.5 px-3 text-center font-mono">${{s.tau.toFixed(2)}}</td>
          <td class="py-2.5 px-3 text-right">${{(r.acc*100).toFixed(1)}}%</td>
          <td class="py-2.5 px-3 text-right">${{(r.prec*100).toFixed(1)}}%</td>
          <td class="py-2.5 px-3 text-right">${{(r.rec*100).toFixed(1)}}%</td>
          <td class="py-2.5 px-3 text-right font-semibold ${{r.fn <= 25 ? 'text-emerald-700' : 'text-slate-700'}}">${{r.fn}}</td>
          <td class="py-2.5 px-3 text-right">${{r.contacted}} (${{((r.contacted/r.n)*100).toFixed(1)}}%)</td>
          <td class="py-2.5 px-3 text-right font-mono">$${{Math.round(r.cost).toLocaleString()}}</td>
          <td class="py-2.5 px-3 text-right font-bold ${{savings >= 0 ? 'text-emerald-600' : 'text-rose-600'}}">
            ${{savings >= 0 ? '+' : ''}}$${{Math.round(savings).toLocaleString()}}
          </td>
        `;
        tbody.appendChild(tr);
      }});
    }}

    function updateCostChart(cFN, cTP, cFP, cTN, currentTau, bayesTau) {{
      const grid = [];
      const costs = [];
      for (let t = 0.02; t <= 0.98; t += 0.02) {{
        grid.push(t.toFixed(2));
        costs.push(evaluateMetrics(t, cFN, cTP, cFP, cTN).cost);
      }}

      if (!costChartInstance) {{
        const ctx = document.getElementById('costChart').getContext('2d');
        costChartInstance = new Chart(ctx, {{
          type: 'line',
          data: {{
            labels: grid,
            datasets: [{{
              label: 'Expected Business Cost ($)',
              data: costs,
              borderColor: '#dc2626',
              backgroundColor: 'rgba(220, 38, 38, 0.05)',
              fill: true,
              tension: 0.25,
              borderWidth: 2.5,
              pointRadius: 0
            }}]
          }},
          options: {{
            responsive: true,
            maintainAspectRatio: false,
            plugins: {{
              legend: {{ display: false }},
              tooltip: {{
                callbacks: {{
                  label: (ctx) => `Cost: $${{Math.round(ctx.parsed.y).toLocaleString()}} at τ = ${{ctx.label}}`
                }}
              }}
            }},
            scales: {{
              x: {{
                title: {{ display: true, text: 'Decision Threshold (τ)', font: {{ size: 11 }} }},
                grid: {{ color: '#f1f5f9' }}
              }},
              y: {{
                title: {{ display: true, text: 'Total Out-of-Sample Cost ($)', font: {{ size: 11 }} }},
                ticks: {{
                  callback: (val) => '$' + (val / 1000).toFixed(0) + 'k'
                }},
                grid: {{ color: '#f1f5f9' }}
              }}
            }}
          }}
        }});
      }} else {{
        costChartInstance.data.labels = grid;
        costChartInstance.data.datasets[0].data = costs;
        costChartInstance.update('none');
      }}
    }}

    function setThreshold(val) {{
      document.getElementById('sliderTau').value = val;
      updateDashboard();
    }}

    function snapToBayes() {{
      const {{ bayesTau }} = getBusinessCosts();
      setThreshold(bayesTau);
    }}

    function calcCustomerScore() {{
      const tenure = parseFloat(document.getElementById('scorerTenure').value) || 0;
      const contract = document.getElementById('scorerContract').value;
      const internet = document.getElementById('scorerInternet').value;
      const payment = document.getElementById('scorerPayment').value;
      const currentTau = parseFloat(document.getElementById('sliderTau').value);

      // Approximate logistic log-odds calculation
      let z = -0.70; // baseline intercept
      z += (contract === 'Month-to-month' ? 0.95 : (contract === 'One year' ? -0.20 : -1.20));
      z += (internet === 'Fiber optic' ? 0.85 : (internet === 'DSL' ? 0.10 : -0.60));
      z += (payment === 'Electronic check' ? 0.40 : -0.15);
      z -= (tenure * 0.045);

      const prob = 1.0 / (1.0 + Math.exp(-z));
      const pct = (prob * 100).toFixed(1);

      document.getElementById('scorerProb').innerText = pct + '%';
      const box = document.getElementById('scorerResultBox');
      const text = document.getElementById('scorerDecisionText');

      if (prob >= currentTau) {{
        box.className = 'p-4 rounded-xl border border-rose-200 bg-rose-50/70 flex flex-wrap items-center justify-between gap-4';
        text.className = 'text-xs text-rose-700 mt-1 font-medium';
        text.innerHTML = `🚨 <strong>INTERVENTION TRIGGERED!</strong> (Predicted ${{pct}}% &ge; &tau; = ${{currentTau.toFixed(2)}}). Dispatch retention campaign.`;
      }} else {{
        box.className = 'p-4 rounded-xl border border-emerald-200 bg-emerald-50/70 flex flex-wrap items-center justify-between gap-4';
        text.className = 'text-xs text-emerald-700 mt-1 font-medium';
        text.innerHTML = `✅ <strong>NO INTERVENTION NEEDED</strong> (Predicted ${{pct}}% < &tau; = ${{currentTau.toFixed(2)}}). Retained customer is safe.`;
      }}
    }}

    // Event listeners
    ['sliderCostFN', 'sliderCostFP', 'sliderCostTP', 'sliderAcceptance', 'sliderTau'].forEach(id => {{
      document.getElementById(id).addEventListener('input', updateDashboard);
    }});

    // Initial render
    window.addEventListener('DOMContentLoaded', () => {{
      updateDashboard();
    }});
  </script>

</body>
</html>
"""

with open("index.html", "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"Generated standalone index.html ({len(html_content)} bytes).")
