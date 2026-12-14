"use strict";

// Весь поиск запускається у Web Worker, щоб довгий точний перебір не блокував
// сторінку. Worker створюється з цього тексту лише після натискання кнопки.
const workerSource = `
  // Кеш має обмежений розмір, щоб пошук не займав надто багато пам'яті.
  // Після заповнення кешу нові стани просто не зберігаються; точність пошуку
  // залишається незмінною, але повторних обчислень може стати більше.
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

  // Підраховує встановлені біти в BigInt-масці. Кожен встановлений біт
  // відповідає одному фрагменту.
  function bitCount(value) {
    let count = 0;
    while (value) {
      value &= value - 1n;
      count += 1;
    }
    return count;
  }

  // Створює граф стикувань і виконує точний пошук найдовшого простого шляху.
  // Вершина графа — конкретний фрагмент; дуга A → B означає, що останні дві
  // цифри A збігаються з першими двома цифрами B.
  function solve(fragments) {
    const count = fragments.length;
    // У масці використаних елементів індекс кожного фрагмента — окремий біт.
    const bits = fragments.map((_, index) => 1n << BigInt(index));
    const bitToIndex = new Map(bits.map((bit, index) => [bit, index]));
    const byPrefix = new Map();
    fragments.forEach((fragment, index) => {
      const prefix = fragment.slice(0, 2);
      if (!byPrefix.has(prefix)) byPrefix.set(prefix, []);
      byPrefix.get(prefix).push(index);
    });

    // Списки сусідів потрібні для перебору переходів, а маски входів і виходів
    // прискорюють перевірки досяжності та оцінку верхньої межі.
    const neighbors = Array.from({ length: count }, () => []);
    const predecessors = Array.from({ length: count }, () => []);
    const outMasks = Array(count).fill(0n);
    const inMasks = Array(count).fill(0n);
    fragments.forEach((fragment, index) => {
      const possibleNext = byPrefix.get(fragment.slice(-2)) || [];
      for (const next of possibleNext) {
        if (next === index) continue;
        neighbors[index].push(next);
        predecessors[next].push(index);
        outMasks[index] |= bits[next];
        inMasks[next] |= bits[index];
      }
    });

    // bestPath — найкращий знайдений ланцюжок, currentPath — поточна гілка DFS.
    let bestPath = [];
    let currentPath = [];
    let checkedStates = 0;
    const seenStates = new Set();
    const indexWidth = BigInt(Math.max(1, (count - 1).toString(2).length));
    const startedAt = Date.now();
    let seed = 2026;
    const randomIndex = (limit) => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed % limit;
    };

    // Швидкі жадібні спроби знаходять початкову нижню межу. Вони не визначають
    // остаточну відповідь, але допомагають раніше відкидати слабкі гілки.
    function greedyPath(start) {
      const path = [start];
      let used = bits[start];
      let current = start;

      while (true) {
        const candidates = neighbors[current].filter((next) => (used & bits[next]) === 0n);
        if (!candidates.length) break;
        const ranked = candidates.map((next) => ({
          index: next,
          options: neighbors[next].filter((candidate) => (used & bits[candidate]) === 0n).length,
        })).sort((a, b) => b.options - a.options || a.index - b.index);
        const choice = ranked[randomIndex(Math.min(3, ranked.length))].index;
        path.push(choice);
        used |= bits[choice];
        current = choice;
      }
      return path;
    }

    const attempts = Math.max(2000, count * 100);
    for (let start = 0; start < count; start += 1) {
      const candidate = greedyPath(start);
      if (candidate.length > bestPath.length) bestPath = candidate;
    }
    for (let attempt = 0; attempt < attempts; attempt += 1) {
      const candidate = greedyPath(randomIndex(count));
      if (candidate.length > bestPath.length) bestPath = candidate;
    }
    // Показуємо початковий варіант, поки точний пошук продовжується.
    self.postMessage({
      type: "progress",
      states: checkedStates,
      elapsed: Date.now() - startedAt,
      bestPath: bestPath.map((index) => fragments[index]),
      initial: true,
    });

    // Повертає всі невикористані фрагменти, до яких ще можна дістатися
    // з поточного. Недосяжні фрагменти точно не ввійдуть у це продовження.
    function reachableMask(current, used) {
      let reachable = 0n;
      let queue = outMasks[current] & ~used;
      while (queue) {
        const bit = queue & -queue;
        queue ^= bit;
        if ((reachable & bit) !== 0n) continue;
        reachable |= bit;
        const index = bitToIndex.get(bit);
        queue |= outMasks[index] & ~used & ~reachable;
      }
      return reachable;
    }

    // Безпечна верхня межа для кількості фрагментів у продовженні.
    // Із поточного фрагмента можна зробити один перший перехід. Кожен інший
    // фрагмент, крім останнього, потребує і доступного входу, і доступного
    // виходу. Межа може бути завищеною, але ніколи не відсікає можливий максимум.
    function upperBound(current, reachable) {
      const reachableCount = bitCount(reachable);
      if (!reachableCount) return 0;
      let bound = (outMasks[current] & reachable) !== 0n ? 1 : 0;
      const possiblePredecessors = reachable | bits[current];
      for (let index = 0; index < count; index += 1) {
        if ((reachable & bits[index]) === 0n) continue;
        let possibleOut = 0;
        let possibleIn = 0;
        for (const next of neighbors[index]) {
          if ((reachable & bits[next]) !== 0n) possibleOut += 1;
        }
        for (const previous of predecessors[index]) {
          if ((possiblePredecessors & bits[previous]) !== 0n) possibleIn += 1;
        }
        bound += Math.min(possibleOut, possibleIn);
      }
      return Math.min(bound, reachableCount);
    }

    // Запам'ятовуємо стан як маску вже використаних фрагментів і поточну
    // вершину. Якщо такий стан повторюється, можливі продовження ті самі.
    function remember(key) {
      if (seenStates.size < CACHE_LIMIT) seenStates.add(key);
    }

    // Пошук у глибину: спробувати кожен дозволений наступний фрагмент,
    // повернутися назад і продовжити з іншого варіанта.
    function search(current, used) {
      checkedStates += 1;
      if (currentPath.length > bestPath.length) {
        bestPath = currentPath.slice();
        self.postMessage({
          type: "progress",
          states: checkedStates,
          elapsed: Date.now() - startedAt,
          bestPath: bestPath.map((index) => fragments[index]),
        });
      }
      if (checkedStates % 100000 === 0) {
        self.postMessage({
          type: "progress",
          states: checkedStates,
          elapsed: Date.now() - startedAt,
          bestPath: bestPath.map((index) => fragments[index]),
        });
      }

      const key = (used << indexWidth) | BigInt(current);
      if (seenStates.has(key)) return;

      const reachable = reachableMask(current, used);
      const reachableCount = bitCount(reachable);
      // Якщо навіть усі досяжні фрагменти не дадуть довшого ланцюжка,
      // цю гілку можна безпечно завершити.
      if (currentPath.length + reachableCount <= bestPath.length) {
        remember(key);
        return;
      }
      if (currentPath.length + upperBound(current, reachable) <= bestPath.length) {
        remember(key);
        return;
      }

      remember(key);
      // Спершу пробуємо варіанти з більшою кількістю продовжень: так довгі
      // ланцюжки частіше знаходяться раніше, а межі стають кориснішими.
      const candidates = neighbors[current]
        .filter((next) => (reachable & bits[next]) !== 0n)
        .map((next) => ({
          index: next,
          options: neighbors[next].filter((candidate) => (reachable & bits[candidate]) !== 0n).length,
        }))
        .sort((a, b) => b.options - a.options || a.index - b.index);

      for (const candidate of candidates) {
        currentPath.push(candidate.index);
        search(candidate.index, used | bits[candidate.index]);
        currentPath.pop();
      }
    }

    const starts = Array.from({ length: count }, (_, index) => index)
      .sort((a, b) => neighbors[b].length - neighbors[a].length || b - a);
    for (const start of starts) {
      currentPath = [start];
      search(start, bits[start]);
    }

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
  const invalid = values.find((value) => !/^\d{6}$/.test(value));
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

  if (activeWorker) activeWorker.terminate();
  latestBestPath = [];
  lastRenderedPath = "";
  results.hidden = true;
  progressCard.hidden = false;
  progressSpinner.hidden = false;
  progressTitle.textContent = "Шукаю найдовший ланцюжок…";
  progressDetail.textContent = "Готую список сумісних фрагментів.";
  solveButton.disabled = true;
  cancelButton.hidden = false;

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
          : "Перевірено " + data.states.toLocaleString("uk-UA") + " варіантів · найкращий зараз — " + bestPath.length + " фрагментів · " + seconds + " с";
      }
    } else if (data.type === "done") {
      displayBest(data.bestPath, true);
      progressTitle.textContent = "Пошук завершено";
      progressDetail.textContent = "Перевірено " + data.states.toLocaleString("uk-UA") + " варіантів за " + (data.elapsed / 1000).toFixed(1) + " с.";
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
