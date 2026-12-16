"use strict";

// Весь поиск запускається у Web Worker, щоб довгий точний перебір не блокував
// сторінку. Worker створюється з цього тексту лише після натискання кнопки.
const workerSource = `
  // Кеш має обмежений розмір, щоб пошук не займав надто багато пам'яті.
  const CACHE_LIMIT = 500000;

  // Головний потік передає сюди список фрагментів. Результат або помилку
  // Worker надсилає назад через postMessage.
  self.onmessage = function(event) {
    try {
      const answer = solve(event.data.fragments);
      self.postMessage({ type: "done", ...answer });
    } catch (error) {
      self.postMessage({ type: "error", message: error.message || String(error) });
    }
  };

  function bitCount(value) {
    let count = 0;
    while (value) {
      value &= value - 1n;
      count += 1;
    }
    return count;
  }

  // Точний пошук найдовшого ланцюжка через ейлерів підграф стикувань:
  // вершини графа — двозначні коди («00»..«99»), дуги — самі фрагменти.
  // Релаксація Min-Cost Max-Flow знаходить найбільший ступінчасто-збалансований
  // підграф, алгоритм Гіргольцера збирає з компонент готові ланцюжки, а
  // розгалуження за розрізом усуває незв'язні цикли.
  function solve(fragments) {
    const count = fragments.length;
    if (!count) {
      return { states: 0, elapsed: 0, bestPath: [] };
    }

    const countBig = BigInt(count);
    const bits = fragments.map((_, index) => 1n << BigInt(index));
    const allMask = (1n << countBig) - 1n;

    const codeSet = new Set();
    for (const fragment of fragments) {
      codeSet.add(fragment.slice(0, 2));
      codeSet.add(fragment.slice(-2));
    }
    const codes = Array.from(codeSet).sort();
    const codeToId = new Map(codes.map((code, idx) => [code, idx]));
    const codeCount = codes.length;

    const edgeU = new Int32Array(count);
    const edgeV = new Int32Array(count);
    const byPrefix = Array.from({ length: codeCount }, () => []);
    for (let index = 0; index < count; index += 1) {
      const u = codeToId.get(fragments[index].slice(0, 2));
      const v = codeToId.get(fragments[index].slice(-2));
      edgeU[index] = u;
      edgeV[index] = v;
      byPrefix[u].push(index);
    }

    const neighbors = Array.from({ length: count }, () => []);
    for (let index = 0; index < count; index += 1) {
      const possibleNext = byPrefix[edgeV[index]];
      for (let i = 0; i < possibleNext.length; i += 1) {
        const next = possibleNext[i];
        if (next !== index) neighbors[index].push(next);
      }
    }

    let bestPath = [0];
    let checkedStates = 0;
    const seenStates = new Set();
    const startedAt = Date.now();

    let seed = 2026;
    const randomIndex = (limit) => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed % limit;
    };

    // Швидкі жадібні спроби дають початкову нижню межу до запуску релаксації.
    function greedyPath(start) {
      const path = [start];
      let used = bits[start];
      let current = start;

      while (true) {
        const adj = neighbors[current];
        const ranked = [];
        for (let i = 0; i < adj.length; i += 1) {
          const next = adj[i];
          if ((used & bits[next]) !== 0n) continue;
          const nextAdj = neighbors[next];
          let options = 0;
          for (let j = 0; j < nextAdj.length; j += 1) {
            if ((used & bits[nextAdj[j]]) === 0n) options += 1;
          }
          ranked.push({ index: next, options });
        }
        if (!ranked.length) break;
        ranked.sort((a, b) => b.options - a.options || a.index - b.index);
        const choice = ranked[randomIndex(Math.min(3, ranked.length))].index;
        path.push(choice);
        used |= bits[choice];
        current = choice;
      }
      return path;
    }

    const attempts = Math.min(400, Math.max(64, count * 2));
    for (let start = 0; start < count; start += 1) {
      const candidate = greedyPath(start);
      if (candidate.length > bestPath.length) bestPath = candidate;
    }
    for (let attempt = 0; attempt < attempts; attempt += 1) {
      const candidate = greedyPath(randomIndex(count));
      if (candidate.length > bestPath.length) bestPath = candidate;
    }

    self.postMessage({
      type: "progress",
      states: checkedStates,
      elapsed: Date.now() - startedAt,
      bestPath: bestPath.map((index) => fragments[index]),
      initial: true,
    });

    function extractEulerianTrail(edgeIds) {
      const adjacency = new Map();
      const inDegree = new Map();
      const outDegree = new Map();

      for (let i = 0; i < edgeIds.length; i += 1) {
        const edgeId = edgeIds[i];
        const u = edgeU[edgeId];
        const v = edgeV[edgeId];
        let list = adjacency.get(u);
        if (!list) {
          list = [];
          adjacency.set(u, list);
        }
        list.push([v, edgeId]);
        outDegree.set(u, (outDegree.get(u) || 0) + 1);
        inDegree.set(v, (inDegree.get(v) || 0) + 1);
      }

      let startNode = edgeU[edgeIds[0]];
      for (const [node, outCount] of outDegree.entries()) {
        if (outCount - (inDegree.get(node) || 0) === 1) {
          startNode = node;
          break;
        }
      }

      const stack = [[startNode, -1]];
      const trail = [];
      while (stack.length) {
        const top = stack[stack.length - 1];
        const outgoing = adjacency.get(top[0]);
        if (outgoing && outgoing.length) {
          const next = outgoing.pop();
          stack.push(next);
        } else {
          stack.pop();
          if (top[1] !== -1) trail.push(top[1]);
        }
      }
      trail.reverse();
      return trail;
    }

    function solveRelaxation(forcedIn, forcedOut) {
      const totalNodes = codeCount + 4;
      const virtIn = codeCount;
      const virtOut = codeCount + 1;
      const source = codeCount + 2;
      const sink = codeCount + 3;

      const adj = Array.from({ length: totalNodes }, () => []);
      function addFlowEdge(u, v, cap, cost, edgeId) {
        const fwdIdx = adj[u].length;
        const revIdx = adj[v].length;
        adj[u].push({ to: v, cap, cost, rev: revIdx, edgeId });
        adj[v].push({ to: u, cap: 0, cost: -cost, rev: fwdIdx, edgeId: -1 });
      }

      const balance = new Int32Array(totalNodes);
      let saturated = 0;
      for (let edgeId = 0; edgeId < count; edgeId += 1) {
        const bit = bits[edgeId];
        if ((forcedOut & bit) !== 0n) continue;
        saturated += 1;
        const u = edgeU[edgeId];
        const v = edgeV[edgeId];
        balance[v] += 1;
        balance[u] -= 1;
        if ((forcedIn & bit) === 0n) {
          addFlowEdge(v, u, 1, 1, edgeId);
        }
      }

      for (let node = 0; node < codeCount; node += 1) {
        addFlowEdge(node, virtIn, 1, 0, -1);
        addFlowEdge(virtOut, node, 1, 0, -1);
      }
      addFlowEdge(virtIn, virtOut, 1, 0, -1);

      let totalSupply = 0;
      for (let node = 0; node < codeCount; node += 1) {
        if (balance[node] > 0) {
          addFlowEdge(source, node, balance[node], 0, -1);
          totalSupply += balance[node];
        } else if (balance[node] < 0) {
          addFlowEdge(node, sink, -balance[node], 0, -1);
        }
      }

      const INF = 1000000000;
      const dist = new Int32Array(totalNodes);
      const parentNode = new Int32Array(totalNodes);
      const parentEdge = new Int32Array(totalNodes);
      const inQueue = new Uint8Array(totalNodes);
      let flow = 0;
      let removedCost = 0;

      while (true) {
        dist.fill(INF);
        parentNode.fill(-1);
        parentEdge.fill(-1);
        inQueue.fill(0);
        dist[source] = 0;
        const queue = [source];
        let head = 0;

        while (head < queue.length) {
          const u = queue[head];
          head += 1;
          inQueue[u] = 0;
          const edgesFromU = adj[u];
          for (let ei = 0; ei < edgesFromU.length; ei += 1) {
            const edge = edgesFromU[ei];
            if (edge.cap > 0 && dist[u] + edge.cost < dist[edge.to]) {
              dist[edge.to] = dist[u] + edge.cost;
              parentNode[edge.to] = u;
              parentEdge[edge.to] = ei;
              if (!inQueue[edge.to]) {
                inQueue[edge.to] = 1;
                queue.push(edge.to);
              }
            }
          }
        }

        if (dist[sink] === INF) break;

        let pushed = INF;
        let cursor = sink;
        while (cursor !== source) {
          const u = parentNode[cursor];
          const ei = parentEdge[cursor];
          if (adj[u][ei].cap < pushed) pushed = adj[u][ei].cap;
          cursor = u;
        }

        cursor = sink;
        while (cursor !== source) {
          const u = parentNode[cursor];
          const ei = parentEdge[cursor];
          const edge = adj[u][ei];
          edge.cap -= pushed;
          adj[edge.to][edge.rev].cap += pushed;
          removedCost += pushed * edge.cost;
          cursor = u;
        }
        flow += pushed;
      }

      if (flow < totalSupply) {
        return { upperBound: -1, keptEdges: [] };
      }

      const keptEdges = [];
      for (let edgeId = 0; edgeId < count; edgeId += 1) {
        if ((forcedIn & bits[edgeId]) !== 0n) keptEdges.push(edgeId);
      }
      for (let node = 0; node < codeCount; node += 1) {
        const list = adj[node];
        for (let i = 0; i < list.length; i += 1) {
          if (list[i].edgeId !== -1 && list[i].cap === 1) {
            keptEdges.push(list[i].edgeId);
          }
        }
      }

      return { upperBound: saturated - removedCost, keptEdges };
    }

    function remember(key) {
      if (seenStates.size < CACHE_LIMIT) seenStates.add(key);
    }

    function recordCandidate(candidatePath) {
      if (candidatePath.length > bestPath.length) {
        bestPath = candidatePath;
        self.postMessage({
          type: "progress",
          states: checkedStates,
          elapsed: Date.now() - startedAt,
          bestPath: bestPath.map((index) => fragments[index]),
        });
      }
    }

    function branchAndBound(forcedIn, forcedOut) {
      const key = (forcedIn << countBig) | forcedOut;
      if (seenStates.has(key)) return;

      checkedStates += 1;
      if (checkedStates % 250 === 0) {
        self.postMessage({
          type: "progress",
          states: checkedStates,
          elapsed: Date.now() - startedAt,
          bestPath: bestPath.map((index) => fragments[index]),
        });
      }

      const { upperBound, keptEdges } = solveRelaxation(forcedIn, forcedOut);
      if (upperBound <= bestPath.length) {
        remember(key);
        return;
      }

      const parent = new Int32Array(codeCount).fill(-1);
      function find(node) {
        let cur = node;
        while (parent[cur] !== cur) {
          parent[cur] = parent[parent[cur]];
          cur = parent[cur];
        }
        return cur;
      }

      for (let i = 0; i < keptEdges.length; i += 1) {
        const edgeId = keptEdges[i];
        const u = edgeU[edgeId];
        const v = edgeV[edgeId];
        if (parent[u] === -1) parent[u] = u;
        if (parent[v] === -1) parent[v] = v;
        const ru = find(u);
        const rv = find(v);
        if (ru !== rv) parent[ru] = rv;
      }

      const components = new Map();
      const componentVertices = new Map();
      for (let i = 0; i < keptEdges.length; i += 1) {
        const edgeId = keptEdges[i];
        const u = edgeU[edgeId];
        const v = edgeV[edgeId];
        const root = find(u);
        let compEdges = components.get(root);
        if (!compEdges) {
          compEdges = [];
          components.set(root, compEdges);
          componentVertices.set(root, new Set());
        }
        compEdges.push(edgeId);
        const verts = componentVertices.get(root);
        verts.add(u);
        verts.add(v);
      }

      for (const compEdges of components.values()) {
        if (compEdges.length > bestPath.length) {
          recordCandidate(extractEulerianTrail(compEdges));
        }
      }

      if (components.size <= 1 || upperBound <= bestPath.length) {
        remember(key);
        return;
      }

      remember(key);

      let smallestRoot = -1;
      let smallestSize = count + 1;
      for (const [root, compEdges] of components.entries()) {
        if (compEdges.length < smallestSize) {
          smallestSize = compEdges.length;
          smallestRoot = root;
        }
      }
      const subVertices = componentVertices.get(smallestRoot);

      let insideMask = 0n;
      let touchingMask = 0n;
      const cutGroups = new Map();
      for (let edgeId = 0; edgeId < count; edgeId += 1) {
        const bit = bits[edgeId];
        if ((forcedOut & bit) !== 0n) continue;
        const u = edgeU[edgeId];
        const v = edgeV[edgeId];
        const uIn = subVertices.has(u);
        const vIn = subVertices.has(v);
        if (uIn && vIn) {
          insideMask |= bit;
          touchingMask |= bit;
        } else if (uIn || vIn) {
          touchingMask |= bit;
          const pairKey = u * codeCount + v;
          let group = cutGroups.get(pairKey);
          if (!group) {
            group = [];
            cutGroups.set(pairKey, group);
          }
          group.push(edgeId);
        }
      }

      let excludedCuts = 0n;
      for (const group of cutGroups.values()) {
        branchAndBound(forcedIn | bits[group[0]], forcedOut | excludedCuts);
        for (let i = 0; i < group.length; i += 1) {
          excludedCuts |= bits[group[i]];
        }
      }

      if ((forcedIn & touchingMask) === 0n) {
        branchAndBound(forcedIn, forcedOut | touchingMask);
      }

      const outsideMask = allMask & ~insideMask;
      if ((forcedIn & outsideMask) === 0n) {
        if (bitCount(insideMask & ~forcedOut) > bestPath.length) {
          branchAndBound(forcedIn, forcedOut | outsideMask);
        }
      }
    }

    branchAndBound(0n, 0n);

    return {
      states: checkedStates,
      elapsed: Date.now() - startedAt,
      bestPath: bestPath.map((index) => fragments[index]),
    };
  }
`;

// Посилання на елементи інтерфейсу, які оновлюються під час вводу й пошуку.
const fileInput = document.getElementById("file-input");
const fragmentsInput = document.getElementById("fragments-input");
const fileName = document.getElementById("file-name");
const dropZone = document.getElementById("drop-zone");
const solveButton = document.getElementById("solve-button");
const clearButton = document.getElementById("clear-button");
const cancelButton = document.getElementById("cancel-button");
const errorMessage = document.getElementById("error-message");
const progressCard = document.getElementById("progress-card");
const progressTitle = document.getElementById("progress-title");
const progressDetail = document.getElementById("progress-detail");
const progressSpinner = document.getElementById("progress-spinner");
const results = document.getElementById("results");
const chainList = document.getElementById("chain-list");
const joinedNumber = document.getElementById("joined-number");
const copyStatus = document.getElementById("copy-status");
let activeWorker = null;
let activeWorkerUrl = null;
let latestBestPath = [];
let lastRenderedPath = "";
let inputFragments = [];
let shouldScrollToResults = false;
let progressScrollTimer = null;

function clearProgressScrollTimer() {
  if (progressScrollTimer !== null) {
    clearTimeout(progressScrollTimer);
    progressScrollTimer = null;
  }
}

function scrollToElement(element) {
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  element.scrollIntoView({
    behavior: prefersReducedMotion ? "auto" : "smooth",
    block: "start",
  });
}

// Показує повідомлення про помилку вводу без перезавантаження сторінки.
function showError(message) {
  errorMessage.textContent = message;
  errorMessage.hidden = false;
}

function clearError() {
  errorMessage.textContent = "";
  errorMessage.hidden = true;
}

// Розбирає текст зі списком чисел і перевіряє формат кожного фрагмента.
// Пробіли та коми є роздільниками; початкові нулі лишаються в рядках.
function parseFragments(text) {
  const values = text.trim().split(/[\s,]+/).filter(Boolean);
  if (!values.length) {
    throw new Error("Додай числа у поле або завантаж текстовий файл.");
  }
  const invalid = values.find((value) => !/^[0-9]{6}$/.test(value));
  if (invalid) {
    throw new Error("Кожен фрагмент має містити рівно шість цифр. Перевір число: " + invalid);
  }
  return values;
}

// Читає обраний користувачем файл локально через File API.
async function readFile(file) {
  if (!file) return;
  try {
    const text = await file.text();
    parseFragments(text);
    fragmentsInput.value = text;
    fileName.textContent = "Завантажено: " + file.name;
    clearError();
  } catch (error) {
    fileName.textContent = "Файл не завантажено";
    showError(error.message);
  }
}

// Підтримуємо і кнопку вибору файлу, і перетягування файлу в область завантаження.
fileInput.addEventListener("change", () => readFile(fileInput.files[0]));
["dragenter", "dragover"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.add("is-dragging");
  });
});
["dragleave", "drop"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove("is-dragging");
  });
});
dropZone.addEventListener("drop", (event) => {
  readFile(event.dataTransfer.files[0]);
});

document.getElementById("load-demo").addEventListener("click", () => {
  fragmentsInput.value = "608017\n248460\n962282\n994725\n177092";
  fileName.textContent = "Завантажено короткий приклад";
  clearError();
  fragmentsInput.focus();
});

// З'єднує фрагменти в число: у кожному наступному відкидаємо дві цифри,
// які вже присутні на стику з попереднім фрагментом.
function joinedValue(path) {
  return path[0] + path.slice(1).map((fragment) => fragment.slice(2)).join("");
}

// Створює візуальну доріжку. Кольори виділяють початок, середину, кінець
// фрагмента та пару цифр, за якою він з'єднується з наступним.
function renderChain(path) {
  chainList.replaceChildren();
  path.forEach((fragment, index) => {
    const item = document.createElement("div");
    item.className = "chain-item";

    const number = document.createElement("span");
    number.className = "chain-index";
    number.textContent = String(index + 1).padStart(2, "0");

    const card = document.createElement("div");
    card.className = "piece-card" + (index === 0 ? " is-first" : "") + (index === path.length - 1 ? " is-last" : "");

    const label = document.createElement("span");
    label.className = "piece-label";
    const labelHint = document.createElement("small");
    labelHint.textContent = index === 0 ? "Перший фрагмент" : "Фрагмент пазла";
    const digits = document.createElement("strong");
    digits.className = "digits-group";
    const prefix = document.createElement("span");
    prefix.className = "digit-prefix";
    prefix.textContent = fragment.slice(0, 2);
    const middle = document.createElement("span");
    middle.className = "digit-middle";
    middle.textContent = fragment.slice(2, 4);
    const suffix = document.createElement("span");
    suffix.className = "digit-suffix";
    suffix.textContent = fragment.slice(4, 6);
    digits.append(prefix, middle, suffix);
    label.append(labelHint, digits);

    card.append(label);
    item.append(number, card);

    const connector = document.createElement("span");
    connector.className = "join-chip" + (index === path.length - 1 ? " is-end" : "");
    connector.textContent = index === path.length - 1
      ? "Кінець"
      : fragment.slice(-2) + " = " + path[index + 1].slice(0, 2);
    item.append(connector);
    chainList.append(item);
  });
}

// Оновлює число, лічильники й картки ланцюжка. Під час пошуку показуємо
// найкращий знайдений варіант, а після завершення позначаємо його як точний.
function displayBest(path, exact, details) {
  if (!path || !path.length) return;
  latestBestPath = path;
  const signature = path.join("|");
  if (signature !== lastRenderedPath) {
    lastRenderedPath = signature;
    const number = joinedValue(path);
    joinedNumber.textContent = number;
    document.getElementById("used-stat").textContent = path.length;
    document.getElementById("digits-stat").textContent = number.length.toLocaleString("uk-UA");
    document.getElementById("total-stat").textContent = inputFragments.length;
    renderChain(path);
    results.hidden = false;
    if (shouldScrollToResults) {
      shouldScrollToResults = false;
      clearProgressScrollTimer();
      requestAnimationFrame(() => scrollToElement(results));
    }
  }

  if (exact) {
    document.getElementById("result-caption").textContent = "Це найдовший можливий ланцюжок для введених фрагментів.";
  } else {
    document.getElementById("result-caption").textContent = "Найкращий ланцюжок, знайдений до зупинки. Максимальна довжина ще не підтверджена.";
  }
  if (details) {
    progressDetail.textContent = details;
  }
}

// Завершує або перериває Worker і звільняє URL створеного скрипту.
function finishWorker() {
  clearProgressScrollTimer();
  if (activeWorker) {
    activeWorker.terminate();
    activeWorker = null;
  }
  if (activeWorkerUrl) {
    URL.revokeObjectURL(activeWorkerUrl);
    activeWorkerUrl = null;
  }
  solveButton.disabled = false;
  cancelButton.hidden = true;
  progressSpinner.hidden = true;
}

// Натискання «Знайти» перевіряє ввід, запускає Worker і приймає його прогрес.
solveButton.addEventListener("click", () => {
  clearError();
  try {
    inputFragments = parseFragments(fragmentsInput.value);
  } catch (error) {
    showError(error.message);
    return;
  }

  finishWorker();
  latestBestPath = [];
  lastRenderedPath = "";
  copyStatus.textContent = "";
  shouldScrollToResults = true;
  results.hidden = true;
  progressCard.hidden = false;
  progressSpinner.hidden = false;
  progressTitle.textContent = "Шукаю найдовший ланцюжок…";
  progressDetail.textContent = "Готую список сумісних фрагментів.";
  solveButton.disabled = true;
  cancelButton.hidden = false;
  progressScrollTimer = setTimeout(() => {
    progressScrollTimer = null;
    if (shouldScrollToResults && results.hidden && !progressCard.hidden) {
      scrollToElement(progressCard);
    }
  }, 150);

  activeWorkerUrl = URL.createObjectURL(new Blob([workerSource], { type: "text/javascript" }));
  activeWorker = new Worker(activeWorkerUrl);
  activeWorker.onmessage = (event) => {
    const data = event.data;
    if (data.type === "progress") {
      const bestPath = data.bestPath || [];
      if (bestPath.length) {
        displayBest(bestPath, false);
        const seconds = Math.max(0, Math.round(data.elapsed / 1000));
        progressDetail.textContent = data.initial
          ? "Початковий ланцюжок: " + bestPath.length + " фрагментів. Тепер перевіряю, чи існує довший."
          : "Перевірено " + data.states.toLocaleString("uk-UA") + " підзадач · найкращий зараз — " + bestPath.length + " фрагментів · " + seconds + " с";
      }
    } else if (data.type === "done") {
      displayBest(data.bestPath, true);
      const durationSeconds = data.elapsed / 1000;
      const formattedDuration = durationSeconds < 1
        ? durationSeconds.toFixed(2)
        : durationSeconds.toFixed(1);
      progressTitle.textContent = "Пошук завершено";
      progressDetail.textContent = "Перевірено " + data.states.toLocaleString("uk-UA") + " підзадач за " + formattedDuration + " с.";
      finishWorker();
    } else if (data.type === "error") {
      finishWorker();
      showError("Не вдалося виконати пошук: " + data.message);
    }
  };
  activeWorker.onerror = () => {
    finishWorker();
    showError("Під час пошуку сталася помилка. Перевір введені дані й спробуй ще раз.");
  };
  activeWorker.postMessage({ fragments: inputFragments });
});

// Зупинка завершує Worker. Показаний результат лишається найкращим знайденим,
// але програма чесно повідомляє, що його максимальність ще не доведена.
cancelButton.addEventListener("click", () => {
  if (!activeWorker) return;
  finishWorker();
  progressTitle.textContent = "Пошук зупинено";
  progressDetail.textContent = "Показано найкращий знайдений варіант; його максимальність не підтверджена.";
  if (latestBestPath.length) displayBest(latestBestPath, false);
});

// Очищуємо введення, статус і попередній результат, щоб почати нове завдання.
clearButton.addEventListener("click", () => {
  if (activeWorker) finishWorker();
  fileInput.value = "";
  fragmentsInput.value = "";
  fileName.textContent = "Файл ще не обрано";
  progressCard.hidden = true;
  results.hidden = true;
  progressSpinner.hidden = false;
  latestBestPath = [];
  lastRenderedPath = "";
  inputFragments = [];
  shouldScrollToResults = false;
  copyStatus.textContent = "";
  clearError();
  fragmentsInput.focus();
});

// Копіюємо число в буфер обміну. Якщо браузер заборонив Clipboard API,
// виділяємо число, щоб його можна було скопіювати клавіатурою.
document.getElementById("copy-button").addEventListener("click", async () => {
  const text = joinedNumber.textContent;
  try {
    await navigator.clipboard.writeText(text);
    copyStatus.textContent = "Скопійовано!";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(joinedNumber);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    copyStatus.textContent = "Виділено — скопіюй комбінацією клавіш.";
  }
});
