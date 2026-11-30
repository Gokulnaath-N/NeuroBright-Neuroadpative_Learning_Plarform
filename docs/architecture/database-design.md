# NeuroBright — Database & Storage Design

**Primary Database:** MongoDB (preserved from `frontend/Backend/server.js`, Mongoose `9.2.4`).  
**Vector Store:** Persistent local FAISS / ChromaDB index under `ml_service/data/vector_index/` (backed by `intfloat/multilingual-e5-small`, 384-dim embeddings).

---

## 1. MongoDB Collections

### 1.1 `users` (Updated from `frontend/Backend/models/User.js`)
```js
{
  _id: ObjectId,
  name: String,           // required, trimmed
  email: String,          // required, unique, lowercase, indexed
  password: String,       // required, bcrypt hashed (selected: false by default)
  role: { type: String, enum: ['learner', 'educator'], default: 'learner' },
  coursesCompleted: Number,
  skillsMastered: Number,
  createdAt: Date,
  updatedAt: Date
}
```
> **Change from baseline:** Remove unbounded `studySessions` embedded array (16 MB BSON risk) and move to `studysessions` collection; keep backward-compatible virtual/projection if needed.

### 1.2 `courses`
```js
{
  _id: ObjectId,
  title: String,          // required
  slug: String,           // unique, indexed
  description: String,
  topics: [String],
  createdBy: ObjectId,    // ref: 'User'
  createdAt: Date
}
```

### 1.3 `contentitems` (Multimodal Learning Materials)
```js
{
  _id: ObjectId,
  courseId: ObjectId,     // ref: 'Course', indexed
  topic: String,          // indexed
  uploadedBy: ObjectId,   // ref: 'User'
  title: String,
  sourceType: { type: String, enum: ['pdf', 'text', 'image', 'audio', 'video'] },
  storagePath: String,    // local path under ml_service/data/uploads/
  chunksCount: Number,
  embeddingModel: String, // e.g., "intfloat/multilingual-e5-small"
  status: { type: String, enum: ['pending', 'indexed', 'failed'], default: 'pending' },
  errorMessage: String,
  createdAt: Date
}
```

### 1.4 `studysessions`
```js
{
  _id: ObjectId,
  userId: ObjectId,       // ref: 'User', indexed
  courseId: ObjectId,     // ref: 'Course', indexed
  topic: String,
  mode: { type: String, enum: ['tutor', 'voice', 'quiz', 'reading'] },
  durationSeconds: Number,
  questionsAsked: Number,
  createdAt: Date         // indexed desc
}
```

### 1.5 `quizattempts`
```js
{
  _id: ObjectId,
  userId: ObjectId,       // ref: 'User', indexed
  courseId: ObjectId,     // ref: 'Course', indexed
  topic: String,          // indexed
  difficulty: { type: String, enum: ['easy', 'medium', 'hard'] },
  questions: [{
    question: String,
    options: [String],
    correctIndex: Number,
    selectedIndex: Number,
    isCorrect: Boolean,
    responseTimeMs: Number
  }],
  score: Number,          // 0..100
  promptVersion: String,
  modelVersion: String,
  createdAt: Date
}
```

### 1.6 `topicmasteries` (Adaptive Learning State)
```js
{
  _id: ObjectId,
  userId: ObjectId,       // compound unique index: (userId, courseId, topic)
  courseId: ObjectId,
  topic: String,
  masteryScore: Number,   // 0.0 .. 1.0 (EWMA of quiz correctness, response time, attempts)
  attemptsCount: Number,
  lastDifficulty: { type: String, enum: ['easy', 'medium', 'hard'] },
  recommendedAction: {
    type: String,
    enum: ['revise_topic', 'try_simpler_explanation', 'attempt_practice_quiz', 'continue_next_topic', 'review_mistakes']
  },
  updatedAt: Date
}
```

---

## 2. Vector Index & Local Artifact Storage

- **Vector Index (`ml_service/data/vector_index/`):**
  - Stores chunk text + 384-d normalized embedding + metadata:
    `{ contentId, courseId, topic, sourceType, chunkIndex, pageOrTimestamp, title }`
  - Supports metadata filtering by `courseId` and optional `topic`.
- **EEG Artifacts (`ml_service/data/` & `ml_service/models/saved/`):**
  - Preserves existing `ml_service/data/raw/*.csv` (`focused`, `drowsy`, `neutral`).
  - Stores model metadata JSON alongside `.pth` (`eegnet_best.meta.json`: `model_version`, `git_commit`, `preprocessing_version`, `split_strategy`, `val_accuracy`, `macro_f1`).
