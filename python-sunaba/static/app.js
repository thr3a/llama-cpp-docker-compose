// 入力値は textContent / value でだけ扱う(innerHTML は使わない)
const $ = (selector) => document.querySelector(selector);

let images = []; // { name, url(data URL) }

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

const button = (text, onclick) => el("button", { type: "button", textContent: text, onclick });
const input = (placeholder, value = "", className = "") =>
  el("input", { type: "text", placeholder, value, className });

// ---- 質問フォーム ----

function addQuestion(id = "", question = { type: "choice", instructions: "", criteria: {} }) {
  const card = el("div", { className: "card" });
  const idInput = input("質問 ID(例: department)", id, "question-id");
  const type = el("select", { className: "question-type" },
    el("option", { value: "choice", textContent: "choice(選択)" }),
    el("option", { value: "score", textContent: "score(段階)" }),
    el("option", { value: "noul", textContent: "noul(はい / いいえ)" }),
  );
  type.value = question.type;
  const instructions = input("instructions(質問文)", question.instructions, "instructions");
  const criteria = el("div", { className: "criteria" });

  type.onchange = () => renderCriteria(criteria, type.value);
  card.append(
    el("div", { className: "row" }, idInput, type, button("削除", () => card.remove())),
    el("div", { className: "row" }, instructions),
    criteria,
  );
  renderCriteria(criteria, question.type, question.criteria);
  $("#questions").append(card);
}

function renderCriteria(container, type, criteria) {
  container.replaceChildren();

  if (type === "noul") {
    container.append(
      el("div", { className: "row" }, input("true の説明(任意)", criteria?.true ?? "", "noul-true")),
      el("div", { className: "row" }, input("false の説明(任意)", criteria?.false ?? "", "noul-false")),
    );
    return;
  }

  const rows = el("div");
  const addRow = (key = "", description = "") => {
    const row = el("div", { className: "row" });
    if (type === "choice") {
      row.append(input("選択肢 ID", key, "option-id"), input("説明(任意)", description, "option-description"));
    } else {
      row.append(input("レベルの説明(上ほど低い)", description, "level"));
    }
    row.append(button("×", () => row.remove()));
    rows.append(row);
  };

  const entries = Object.entries(criteria ?? {});
  if (entries.length) {
    entries.forEach(([key, description]) => addRow(key, description ?? ""));
  } else {
    addRow();
    addRow();
  }
  container.append(rows, button(type === "choice" ? "+ 選択肢" : "+ レベル", () => addRow()));
}

// 同じキーはオブジェクトにすると黙って上書きされるので、ここで弾く
function toObject(pairs, label) {
  const result = {};
  for (const [key, value] of pairs) {
    if (!key) throw new Error(`${label}が空です`);
    if (Object.hasOwn(result, key)) throw new Error(`${label}「${key}」が重複しています`);
    result[key] = value;
  }
  return result;
}

function collectQuestions() {
  const pairs = [...document.querySelectorAll("#questions .card")].map((card) => {
    const id = card.querySelector(".question-id").value.trim();
    const type = card.querySelector(".question-type").value;
    const question = { type, instructions: card.querySelector(".instructions").value };

    if (type === "choice") {
      const options = [...card.querySelectorAll(".option-id")].map((node) => [
        node.value.trim(),
        node.parentElement.querySelector(".option-description").value || null,
      ]);
      question.criteria = toObject(options, `質問「${id}」の選択肢 ID`);
    } else if (type === "score") {
      question.criteria = [...card.querySelectorAll(".level")].map((node) => node.value);
    } else {
      const yes = card.querySelector(".noul-true").value;
      const no = card.querySelector(".noul-false").value;
      if (yes || no) question.criteria = { true: yes, false: no };
    }
    return [id, question];
  });
  if (!pairs.length) throw new Error("質問を追加してください");
  return toObject(pairs, "質問 ID");
}

// ---- 画像 ----

const readDataUrl = (blob) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });

async function addImages(files) {
  $("#error").textContent = "";
  for (const file of files) {
    if (images.length >= MAX_IMAGES) {
      $("#error").textContent = `画像は ${MAX_IMAGES} 枚までです`;
      break;
    }
    images.push({ name: file.name, url: await readDataUrl(file) });
  }
  renderPreviews();
}

function renderPreviews() {
  $("#previews").replaceChildren(
    ...images.map((image, index) =>
      el("figure", {},
        el("img", { src: image.url, alt: image.name, title: image.name }),
        button("削除", () => {
          images.splice(index, 1);
          renderPreviews();
        }),
      ),
    ),
  );
}

// ---- サンプル ----

async function loadSample(sample) {
  $("#state").value =
    typeof sample.state === "string" ? sample.state : JSON.stringify(sample.state, null, 2);
  $("#questions").replaceChildren();
  Object.entries(sample.questions).forEach(([id, question]) => addQuestion(id, question));

  images = [];
  renderPreviews();
  if (sample.image) {
    const response = await fetch(sample.image);
    if (!response.ok) {
      $("#error").textContent = "サンプル画像を読み込めません";
      return;
    }
    await addImages([new File([await response.blob()], "sample.jpg", { type: "image/jpeg" })]);
  }
}

// ---- 実行と結果表示 ----

function bar(label, probability) {
  const fill = el("div", { className: "fill" });
  fill.style.width = `${probability * 100}%`;
  return el("div", { className: "bar" },
    el("span", { textContent: label }),
    el("div", { className: "track" }, fill),
    el("span", { textContent: `${(probability * 100).toFixed(1)}%` }),
  );
}

function answerCard(id, answer, question) {
  const card = el("div", { className: "card" }, el("strong", { textContent: id }),
    el("div", { className: "muted", textContent: question.instructions }));
  let summary;

  if (answer.type === "noul") {
    summary = "「はい」の確率";
    card.append(bar("はい", answer.noul), bar("いいえ", 1 - answer.noul));
  } else if (answer.type === "choice") {
    summary = `判定: ${answer.choice} / confidence: ${answer.confidence.toFixed(3)}`;
    // 入力した順に並べる
    for (const key of Object.keys(question.criteria)) {
      card.append(bar(key, answer.probabilities[key]));
    }
  } else {
    summary = `score: ${answer.score.toFixed(2)} / confidence: ${answer.confidence.toFixed(3)}`;
    for (const [level, description] of Object.entries(answer.legend)) {
      card.append(bar(`${level}: ${description}`, answer.probabilities[level]));
    }
  }
  card.append(el("div", { className: "muted", textContent: summary }));
  return card;
}

async function run() {
  $("#error").textContent = "";
  $("#meta").textContent = "";
  $("#answers").replaceChildren();
  $("#raw").hidden = true;
  $("#run").disabled = true;
  $("#run").textContent = "判定中…";

  try {
    const questions = collectQuestions();
    const response = await fetch("/api/decide", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ state: $("#state").value, questions, images: images.map((i) => i.url) }),
    });
    if (response.status === 413) throw new Error("画像の合計サイズが大きすぎます");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);

    $("#raw-request").textContent = JSON.stringify(data.request, null, 2);
    $("#raw-response").textContent = JSON.stringify(data.response, null, 2);
    $("#raw-curl").textContent = data.curl;
    $("#raw").hidden = false;

    const tokens = data.response.usage?.input_tokens;
    $("#meta").textContent =
      `処理時間: ${data.elapsed_ms} ms` + (tokens ? ` / input_tokens: ${tokens}` : "");

    if (data.status !== 200) {
      throw new Error(`HTTP ${data.status}: ${data.response.error?.message ?? "エラー"}`);
    }
    $("#answers").replaceChildren(
      ...Object.keys(questions).map((id) => answerCard(id, data.response.answers[id], questions[id])),
    );
  } catch (error) {
    $("#error").textContent = error.message;
  } finally {
    $("#run").disabled = false;
    $("#run").textContent = "判定する";
  }
}

// ---- 初期化 ----

$("#samples").append(...SAMPLES.map((sample) => button(sample.name, () => loadSample(sample))));
$("#add-question").onclick = () => addQuestion();
$("#files").onchange = async (event) => {
  await addImages(event.target.files);
  event.target.value = ""; // 同じファイルを選び直せるようにする
};
$("#run").onclick = run;
loadSample(SAMPLES[0]);
