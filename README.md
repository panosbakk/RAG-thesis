# Local AI RAG Assistant

Μια τοπική εφαρμογή **Retrieval-Augmented Generation (RAG)** χτισμένη με Streamlit, Docker και Ollama, η οποία επιτρέπει την υποβολή ερωτήσεων και την άντληση πληροφοριών απευθείας από τοπικά αρχεία **PDF, Markdown και Excel**.

---

## Προαπαιτούμενα (Prerequisites)

Για να τρέξετε την εφαρμογή τοπικά στον υπολογιστή σας, θα χρειαστείτε:
1. **Docker & Docker Compose** (π.χ. Docker Desktop για macOS/Windows ή Docker Engine για Linux).
2. **Ollama** για την τοπική εκτέλεση του γλωσσικού μοντέλου (LLM).
3. *(Μόνο αν τρέξετε τον κώδικα εκτός Docker)* **Python 3.9+** (προτείνεται 3.10+).

---

## Ρύθμιση του Ollama

Πριν ξεκινήσετε το Docker container, βεβαιωθείτε ότι το LLM τρέχει τοπικά μέσω του Ollama:
1. Εγκαταστήστε το **Ollama** από το [ollama.com](https://ollama.com) και ξεκινήστε το (η εφαρμογή Ollama, ή `ollama serve` στο τερματικό). Ο server ακούει στη διεύθυνση `http://localhost:11434`.
2. Κατεβάστε το μοντέλο που επιθυμείτε (το προεπιλεγμένο του project είναι το `nemotron-3-nano:4b`):
   ```bash
   ollama pull nemotron-3-nano:4b
   ```
3. Ελέγξτε ότι ο server απαντά: ανοίξτε το `http://localhost:11434` (πρέπει να εμφανιστεί το μήνυμα *Ollama is running*) ή τρέξτε `ollama list`.

Όλες οι κλήσεις προς το LLM περνούν από το αρχείο `llm_client.py`. Η διεύθυνση του server και το μοντέλο ρυθμίζονται:
* με τη μεταβλητή περιβάλλοντος `OLLAMA_BASE_URL` (προεπιλογή: `http://localhost:11434`),
* ή μέσα στον κώδικα, με `LLMClient(model="...", base_url="...")`.

> **Σημείωση για Docker:** Αν η εφαρμογή τρέχει μέσα σε container, το `localhost` είναι το ίδιο το container και όχι ο υπολογιστής σας. Στο Docker Desktop (macOS/Windows) ορίστε `OLLAMA_BASE_URL=http://host.docker.internal:11434`, ώστε το container να φτάνει το Ollama του host. Σε Linux προσθέστε στο service `extra_hosts: ["host.docker.internal:host-gateway"]` και ξεκινήστε το Ollama με `OLLAMA_HOST=0.0.0.0`.

---

## Εντολές Docker (Build, Run & Stop)

Τοποθετήστε τα αρχεία που θέλετε να αναλύσετε (`.pdf`, `.md`, `.xlsx`) μέσα στον φάκελο `DATA/` του project. Επιτρέπονται υποφάκελοι.

* **Build και εκκίνηση της εφαρμογής (με ζωντανά logs στο τερματικό):**
  ```bash
  docker compose up --build
  ```

* **Build και εκκίνηση στο παρασκήνιο (background / detached mode):**
  ```bash
  docker compose up -d --build
  ```

* **Προβολή των logs (όταν τρέχει σε background mode):**
  ```bash
  docker compose logs -f
  ```

* **Τερματισμός και καθαρισμός των containers:**
  ```bash
  docker compose down
  ```

Αφού ξεκινήσει, η εφαρμογή είναι προσβάσιμη στον browser σας στη διεύθυνση: `http://localhost:8501`

> **Σημείωση:** Την πρώτη φορά που θα χρησιμοποιηθεί ένα μοντέλο embeddings, κατεβαίνει αυτόματα από το Hugging Face (π.χ. ~90 MB για το SBERT `all-MiniLM-L6-v2`, ~2,3 GB για το M3). Για να μην κατεβαίνει ξανά σε κάθε νέο container, προσαρτήστε τον φάκελο cache (`~/.cache/huggingface`) ως volume.

---

## Εγκατάσταση εξαρτήσεων (εκτός Docker)

```bash
pip install pypdfium2 openpyxl pyyaml requests numpy torch transformers streamlit
```

| Βιβλιοθήκη | Χρήση |
|---|---|
| `pypdfium2` | Εξαγωγή κειμένου από PDF |
| `openpyxl` | Ανάγνωση αρχείων Excel (`.xlsx`) |
| `pyyaml` | Ανάγνωση του YAML front matter των αρχείων Markdown |
| `requests` | Επικοινωνία με τον server του Ollama (`llm_client.py`) |
| `numpy` | Πράξεις με διανύσματα |
| `torch`, `transformers` | Μοντέλα embeddings (SBERT, E5, M3) |
| `streamlit` | Γραφικό περιβάλλον της εφαρμογής |

> Αν χρησιμοποιείτε Docker, οι ίδιες βιβλιοθήκες πρέπει να υπάρχουν στο `requirements.txt` που εγκαθίσταται από το `Dockerfile`.

---

## Δομή του Project

```
.
├── DATA/                     # Αρχεία εισόδου (.pdf, .md, .xlsx)
├── loaders/                  # Φόρτωση αρχείων → documents
│   ├── base_loader.py        #   BaseLoader (abstract class)
│   ├── pdf_loader.py         #   PDFLoader
│   ├── markdown_loader.py    #   MarkdownLoader
│   └── excel_loader.py       #   ExcelLoader
├── chunkers/                 # Τεμαχισμός κειμένου → chunks
│   ├── base_chunker.py       #   BaseChunker (abstract class)
│   ├── fixed.py              #   FixedChunker
│   ├── recursive.py          #   RecursiveChunker
│   ├── semantic.py           #   SemanticChunker
│   └── proposition.py         #   PropositionChunker (χρησιμοποιεί LLM)
├── embedders/                # Μετατροπή κειμένου → διανύσματα
│   ├── base_embedder.py      #   BaseEmbedder (abstract class)
│   ├── transformer_embedder.py # Κοινός μηχανισμός (tokenizer, pooling, batching)
│   ├── sbert.py     #   SBERTEmbedder
│   ├── e5.py        #   E5Embedder
│   └── m3.py        #   M3Embedder
├── llm_client.py             # Επικοινωνία με το Ollama (HTTP API)
└── test_*.py                 # Scripts δοκιμών
```

Κάθε βήμα ακολουθεί το ίδιο μοτίβο: μια **abstract class** ορίζει το «συμβόλαιο» και κάθε στρατηγική/μοντέλο είναι μια υποκλάση της. Για να προσθέσετε νέο loader, chunker ή embedder αρκεί να γράψετε μια νέα υποκλάση και να την καταχωρίσετε στο `__init__.py` του αντίστοιχου φακέλου (για chunkers και embedders μέσω του `create_chunker(...)` / `create_embedder(...)`).

---

## Αρχιτεκτονική & Εξήγηση Κώδικα

Η εφαρμογή υλοποιεί έναν πλήρη μηχανισμό RAG χωρίς εξωτερικές vector databases. Η ροή είναι:

```
Αρχεία (DATA/) → Loaders → Chunkers → Vectorization (TF-IDF ή Embedders) → Top-k Retrieval → Prompt → LLM (Ollama)
```

### 1. Φόρτωση αρχείων (Loaders)

Η εφαρμογή σαρώνει τον φάκελο `DATA/` και επιλέγει τον κατάλληλο loader ανάλογα με την κατάληξη του αρχείου. Κάθε loader επιστρέφει μια λίστα από **documents** με την ίδια μορφή:

```python
{
    "source": "REGILIENCE/report.pdf",          # η διαδρομή του αρχείου (σχετική με το DATA/)
    "content": "...το κείμενο...",
    "metadata": {"filetype": "PDF", "num_pages": 11},
}
```

* **`PDFLoader`:** Εξάγει το κείμενο κάθε σελίδας με την `pypdfium2`, κανονικοποιεί τις αλλαγές γραμμής (`\r\n` → `\n`) και ενώνει τις σελίδες με κενή γραμμή. Με `PDFLoader(per_page=True)` κάθε σελίδα γίνεται ξεχωριστό document με το `page_number` στα metadata (η αρίθμηση ξεκινά από το 0). *(Σημείωση: Αρχεία PDF που αποτελούνται αποκλειστικά από σαρωμένες εικόνες χωρίς OCR παραλείπονται αυτόματα).*
* **`MarkdownLoader`:** Διαβάζει το YAML front matter (το block `--- ... ---` στην αρχή του αρχείου) και το μετατρέπει σε **metadata** (π.χ. `collection`, `section`, `url`, `hierarchy`). Επιπλέον καθαρίζει το κείμενο: αφαιρεί εικόνες και ενσωματωμένα βίντεο, και κρατά μόνο το κείμενο των συνδέσμων (χωρίς τα URLs).
* **`ExcelLoader`:** Μετατρέπει κάθε φύλλο σε κείμενο (ένα document ανά φύλλο, με τα κελιά κάθε γραμμής ενωμένα με ` | `). Έχει σχεδιαστεί για φύλλα τύπου φόρμας/πρότυπου: παραλείπει τις κενές γραμμές, τις γραμμές-placeholders (μόνο αριθμητές `1, 2, 3…` ή προεπιλεγμένες τιμές `0/1`), τις τιμές σφάλματος τύπων (`#DIV/0!` κ.ά.) και τις διπλές γραμμές. Τα μεγάλα φύλλα σπάνε σε μέρη των ~3000 χαρακτήρων.

### 2. Chunking (Στρατηγικές τεμαχισμού)

Επειδή τα γλωσσικά μοντέλα έχουν περιορισμένο παράθυρο μνήμης (context window) και η αναζήτηση σε ολόκληρα έγγραφα μειώνει την ακρίβεια, το κείμενο τεμαχίζεται σε μικρότερα, διαχειρίσιμα κομμάτια (**chunks**). Με αυτόν τον τρόπο, το σύστημα μπορεί να εντοπίσει με ακρίβεια τη συγκεκριμένη παράγραφο που περιέχει την απάντηση. Υποστηρίζονται τέσσερις στρατηγικές:

| Στρατηγική | Πώς λειτουργεί | Χαρακτηριστικά |
|---|---|---|
| `fixed` | Παράθυρα σταθερού αριθμού λέξεων (`max_words`) που ολισθαίνουν κατά `max_words - overlap`, ώστε διαδοχικά chunks να μοιράζονται `overlap` λέξεις | Απλή και γρήγορη, αλλά αγνοεί τα όρια προτάσεων και παραγράφων |
| `recursive` | Σπάει το κείμενο πρώτα σε παραγράφους, μετά σε γραμμές, προτάσεις και τέλος λέξεις, ώστε κάθε κομμάτι να χωράει στο `max_words`· τα μικρά γειτονικά κομμάτια συγχωνεύονται | Ακολουθεί τη φυσική δομή του κειμένου |
| `semantic` | Ομαδοποιεί διαδοχικές προτάσεις και ξεκινά νέο chunk όταν η ομοιότητα Jaccard των λέξεών τους πέσει κάτω από το `threshold` | Δεν χρειάζεται μοντέλο |
| `proposition` | Το LLM ξαναγράφει κάθε απόσπασμα ως λίστα από σύντομες, αυτοτελείς, ατομικές προτάσεις (με αντικατάσταση των αντωνυμιών) και κάθε πρόταση γίνεται chunk (*Dense X Retrieval*) | Απαιτεί το Ollama· πιο αργή, αλλά με πολύ στοχευμένα chunks |

Κάθε chunk είναι ένα dictionary με τα πεδία `source`, `content`, `tokens` (οι λέξεις του chunk, για keyword αναζήτηση), `strategy` και `metadata` (τα metadata του document από το οποίο προήλθε, π.χ. αριθμός σελίδας ή URL).

```python
from chunkers import create_chunker

chunker = create_chunker("recursive", max_words=80, overlap=15)
chunks = chunker.chunk_documents(documents)   # documents: η έξοδος των loaders
```

Οι παράμετροι που δεν ορίζονται παίρνουν την προεπιλογή της κάθε στρατηγικής. Αν το Ollama δεν είναι προσβάσιμο, το `proposition` γυρνά σε απλό διαχωρισμό προτάσεων και καταγράφει προειδοποίηση.

### 3. Επικοινωνία με το LLM (`llm_client.py`)

Η κλάση `LLMClient` στέλνει αιτήματα στο endpoint `/api/chat` του Ollama μέσω HTTP. Οι απαντήσεις αποθηκεύονται σε cache στον δίσκο (`.chunk_cache/`), ώστε η ίδια ερώτηση (ίδιο μοντέλο, prompt και παράμετροι) να μην ξαναϋπολογίζεται σε επόμενες εκτελέσεις. Αν ο server δεν απαντά ή η απάντηση δεν είναι έγκυρη, ρίχνεται το σφάλμα `LLMError`. Η μέθοδος `is_available()` ελέγχει γρήγορα αν ο server τρέχει.

### 4. Μετατροπή κειμένου σε διανύσματα (Vectorization)

Για να επεξεργαστεί ο υπολογιστής τα chunks, πρέπει να μετατραπούν σε αριθμητικά διανύσματα (vectors). Υπάρχουν δύο προσεγγίσεις.

#### 4.1 Custom TF-IDF Vectorizer (λεξιλογικό baseline)

Χρησιμοποιείται ένας custom **TF-IDF (Term Frequency - Inverse Document Frequency)** vectorizer:
* **`fit()`:** Αναλύει όλα τα διαθέσιμα chunks, χτίζει το dictionary **vocabulary** των μοναδικών λέξεων και υπολογίζει το **IDF** (Inverse Document Frequency) για κάθε όρο:
  $$\text{IDF}(t) = \log\left(\frac{N}{\text{df}(t)}\right)$$
  όπου $N$ ο συνολικός αριθμός των chunks και $\text{df}(t)$ ο αριθμός των chunks που περιέχουν τον όρο $t$. Έτσι, λέξεις που εμφανίζονται παντού (όπως άρθρα ή συνδετικές λέξεις) λαμβάνουν μικρότερο βάρος, ενώ σπάνιοι, σημαντικοί όροι λαμβάνουν υψηλότερο βάρος.
* **`transform()`:** Μετατρέπει οποιοδήποτε κείμενο (είτε ένα chunk είτε την ερώτηση του χρήστη) σε ένα διάνυσμα διαστάσεων ίσων με το μέγεθος του λεξιλογίου. Κάθε θέση του διανύσματος παίρνει την τιμή $\text{TF}(t, d) \times \text{IDF}(t)$, αποτυπώνοντας τη σημασία κάθε λέξης στο συγκεκριμένο απόσπασμα.

Το TF-IDF βρίσκει μόνο **κοινές λέξεις**: μια ερώτηση και ένα chunk που λένε το ίδιο πράγμα με διαφορετικές λέξεις (ή σε διαφορετική γλώσσα) δεν θα ταιριάξουν.

#### 4.2 Μοντέλα Embeddings (σημασιολογική αναζήτηση)

Τα μοντέλα embeddings μετατρέπουν ένα κείμενο σε διάνυσμα, έτσι ώστε κείμενα με παρόμοιο **νόημα** να έχουν κοντινά διανύσματα, ακόμη και χωρίς κοινές λέξεις. Όλα στηρίζονται στον ίδιο μηχανισμό (`TransformerEmbedder`):

```
κείμενο → tokenizer → transformer → pooling → κανονικοποίηση → διάνυσμα
```

Τα κείμενα επεξεργάζονται σε batches παρόμοιου μήκους (*smart batching*) για λιγότερο padding, και τα αποτελέσματα επιστρέφονται πάντα με την αρχική σειρά. Για τη σωστή χρήση σε retrieval, τα chunks μετατρέπονται με `embed_documents()` και οι ερωτήσεις με `embed_queries()`.

| Μοντέλο | Εργασία | Προεπιλεγμένο checkpoint | Pooling | Μέγιστο μήκος | Γλώσσες |
|---|---|---|---|---|---|
| **SBERT** | Reimers & Gurevych, 2019 | `sentence-transformers/all-MiniLM-L6-v2` (384 διαστάσεις) | mean | 256 tokens | Αγγλικά (για ελληνικά: `paraphrase-multilingual-MiniLM-L12-v2`) |
| **E5** | Wang et al., 2022 | `intfloat/e5-base` | mean | 512 tokens | Αγγλικά (για ελληνικά: `intfloat/multilingual-e5-base`) |
| **M3** | Chen et al., 2024 | `BAAI/bge-m3` (1024 διαστάσεις) | CLS | 8192 tokens | 100+ γλώσσες, μαζί και ελληνικά |

* **SBERT:** Προσθέτει μια πράξη *pooling* πάνω από την έξοδο του BERT, ώστε κάθε πρόταση να δίνει ένα διάνυσμα σταθερού μεγέθους. Στην εκπαίδευση χρησιμοποιείται «σιαμαίο» δίκτυο (δύο αντίγραφα με κοινά βάρη) πάνω σε ζεύγη προτάσεων. Διατίθενται οι τρεις στρατηγικές pooling της εργασίας: `mean` (προεπιλογή), `cls` και `max`.
* **E5:** Εκπαιδεύεται με contrastive learning σε ~270 εκατομμύρια ζεύγη κειμένων. Χρησιμοποιεί **προθέματα**: `"query: "` μπροστά από τις ερωτήσεις και `"passage: "` μπροστά από τα chunks. Τα προσθέτει αυτόματα ο `E5Embedder`· χωρίς αυτά η ποιότητα πέφτει. Λόγω της θερμοκρασίας εκπαίδευσης (0,01), οι τιμές ομοιότητας του E5 κυμαίνονται σε στενό, υψηλό εύρος (περίπου 0,7–1,0), οπότε αξιοποιείται μόνο η **κατάταξη** και όχι η απόλυτη τιμή.
* **M3:** Ένα ενιαίο μοντέλο (XLM-RoBERTa) δίνει **τρεις αναπαραστάσεις** από ένα μόνο πέρασμα:
  1. **Dense:** το κανονικοποιημένο διάνυσμα του πρώτου token (`[CLS]`).
  2. **Sparse (λεξιλογικό):** ένα βάρος $w_t = \text{ReLU}(\mathbf{W}_{lex}^T \mathbf{H}[i])$ για κάθε token· όταν ένας όρος εμφανίζεται πολλές φορές κρατιέται το μέγιστο βάρος του.
  3. **Multi-vector (ColBERT):** ένα κανονικοποιημένο διάνυσμα για κάθε token.

  Το τελικό σκορ του υβριδικού retrieval συνδυάζει τα τρία:
  $$s_{rank} = w_1 \cdot s_{dense} + w_2 \cdot s_{lex} + w_3 \cdot s_{mul}$$
  όπου $s_{dense}$ είναι το εσωτερικό γινόμενο των dense διανυσμάτων, $s_{lex}$ το άθροισμα $w_{q,t} \cdot w_{p,t}$ πάνω στους κοινούς όρους ερώτησης-chunk και $s_{mul}$ ο μέσος όρος, πάνω στα tokens της ερώτησης, της μέγιστης ομοιότητάς τους με τα tokens του chunk. Τα προεπιλεγμένα βάρη της εργασίας είναι $(w_1, w_2, w_3) = (1,\ 0.3,\ 1)$. Η multi-vector αναπαράσταση αποθηκεύει ένα διάνυσμα ανά token και είναι μεγάλη· χρησιμοποιείται κυρίως για **re-ranking** των υποψηφίων που βρέθηκαν με το dense (και το sparse).

```python
from embedders import create_embedder

embedder = create_embedder("e5")   # ή "sbert", "m3"
doc_vectors = embedder.embed_documents([c["content"] for c in chunks])
query_vectors = embedder.embed_queries(["Πώς χρηματοδοτείται η προσαρμογή;"])
scores = query_vectors @ doc_vectors.T
```

### 5. Cosine Similarity & Top-$k$ Retrieval

Όταν ο χρήστης υποβάλλει μια ερώτηση (query) μέσω του Streamlit:
1. Το query μετατρέπεται σε διάνυσμα $\mathbf{q}$, είτε με τη μέθοδο `transform()` του TF-IDF vectorizer είτε με τη μέθοδο `embed_queries()` ενός μοντέλου embeddings. Τα chunks έχουν μετατραπεί με τον ίδιο τρόπο (`transform()` ή `embed_documents()`).
2. Υπολογίζεται η **ομοιότητα συνημιτόνου (Cosine Similarity)** ανάμεσα στο διάνυσμα της ερώτησης $\mathbf{q}$ και στο διάνυσμα κάθε chunk $\mathbf{c}_i$:
   $$\text{similarity}(\mathbf{q}, \mathbf{c}_i) = \frac{\mathbf{q} \cdot \mathbf{c}_i}{\|\mathbf{q}\| \|\mathbf{c}_i\|}$$
   Το αποτέλεσμα είναι ανεξάρτητο από το μήκος του κειμένου. Τα διανύσματα των embedders είναι ήδη κανονικοποιημένα (μήκος 1), οπότε η ομοιότητα συνημιτόνου ισούται με το απλό εσωτερικό γινόμενο. Οι τιμές εξαρτώνται από το μοντέλο: στο TF-IDF κυμαίνονται στην πράξη μεταξύ $0.30-0.40$, ενώ στο E5 είναι πολύ υψηλότερες. Γι' αυτό μετράει η **σειρά κατάταξης** και όχι η απόλυτη τιμή.
3. **Retrieve Top-k:** Τα chunks ταξινομούνται σε φθίνουσα σειρά με βάση το σκορ ομοιότητας και επιλέγονται τα **$k$ πιο σχετικά** αποσπάσματα. Αυτά ενσωματώνονται δυναμικά στο prompt που αποστέλλεται στο τοπικό LLM του Ollama, ώστε το μοντέλο να συνθέσει την τελική απάντηση βασιζόμενο αποκλειστικά στα δεδομένα των εγγράφων σας.

---

## Δοκιμές (Test scripts)

Τα scripts `test_*.py` τρέχουν από τον κεντρικό φάκελο του project και επιτρέπουν να δείτε τι παράγει κάθε κομμάτι ξεχωριστά:

```bash
# Φορτώνει ένα PDF από το DATA/ και το τεμαχίζει με proposition chunking (χρειάζεται το Ollama)
python3 test_chunk.py D2.3 --first-words 600

# Δοκιμή μοντέλου embeddings σε δείγμα προτάσεων (sbert | e5 | m3)
python3 test_embed.py sbert
python3 test_embed.py e5 --model intfloat/multilingual-e5-base
python3 test_embed.py m3
```

Υπάρχουν επίσης scripts που δοκιμάζουν έναν-έναν τους loaders (PDF, Markdown, Excel) και τους εμφανίζουν βήμα προς βήμα.

---

## Βιβλιογραφία

* Reimers, N. & Gurevych, I. (2019). *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks.* arXiv:1908.10084
* Wang, L. et al. (2022). *Text Embeddings by Weakly-Supervised Contrastive Pre-training* (E5). arXiv:2212.03533
* Chen, J. et al. (2024). *M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation.* arXiv:2402.03216
* Chen, T. et al. (2023). *Dense X Retrieval: What Retrieval Granularity Should We Use?* (proposition chunking)