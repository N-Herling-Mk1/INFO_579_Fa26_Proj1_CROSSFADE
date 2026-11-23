// =============================================================================
// CROSSFADE · INFO 579 Project 3 · Task 2: collection_creation.js
// info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh)
//
// Creates the `tracks` collection: one document per recording, with its artist,
// every model score and each score's ten genre probabilities embedded (6 Project 1
// tables: track, artist, track_score, scoring_model, genre_probability, genre).
// Run in mongosh:   mongosh --file collection_creation.js
// =============================================================================

// Work in the CROSSFADE database. MongoDB creates it on the first write below.
db = db.getSiblingDB("crossfade");

// Start from a clean collection so the script can be re-run during development:
// a second run would otherwise fail on duplicate _id values.
db.tracks.drop();

// Create `tracks` with a $jsonSchema validator that carries the Project 1 table
// rules into MongoDB: NOT NULL columns become required fields, ENUM columns become
// enums, CHECK constraints become minimum/maximum bounds, and column types become
// BSON types (DECIMAL -> decimal, DATE/DATETIME -> date, BINARY -> binData,
// BIT -> bool). The ingest pipeline (UC-04) then cannot store a probability of 1.2,
// a negative duration, or an ingest status the moderation queue does not know.
db.createCollection("tracks", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["_id", "title", "duration", "release_date", "audio_checksum", "ingest_status", "artist", "scores"],
    properties: {
      _id:            { bsonType: "int", minimum: 0, description: "track_id (Project 1 PK)" },
      title:          { bsonType: "string", maxLength: 128 },
      duration:       { bsonType: "int", minimum: 1, maximum: 65535, description: "seconds; ck_track_1 duration > 0" },
      release_date:   { bsonType: "date" },
      audio_checksum: { bsonType: "binData", description: "SHA-256 of the audio, BINARY(32)" },
      ingest_status:  { enum: ["awaiting scoring", "scored", "rejected"] },
      artist: {
        bsonType: "object",
        required: ["artist_id", "stage_name", "joined_date", "payout_rate", "verified"],
        properties: {
          artist_id:   { bsonType: "int", minimum: 0 },
          stage_name:  { bsonType: "string", maxLength: 64 },
          country:     { bsonType: ["string", "null"], minLength: 2, maxLength: 2, description: "ISO 3166-1 alpha-2; NULL allowed" },
          joined_date: { bsonType: "date" },
          payout_rate: { bsonType: "decimal", exclusiveMinimum: true, minimum: 0, maximum: 1, description: "ck_artist_1 payout_rate > 0" },
          verified:    { bsonType: "bool" }
        }
      },
      scores: {
        bsonType: "array",
        items: {
          bsonType: "object",
          required: ["model", "top_genre", "top_probability", "posterior_entropy", "scored_on", "probabilities"],
          properties: {
            model: {
              bsonType: "object",
              required: ["model_id", "version_label", "fusion_type", "embedding_dimension", "segment_length", "training_corpus", "holdout_accuracy", "deployed_on"],
              properties: {
                model_id:            { bsonType: "int", minimum: 0, maximum: 255 },
                version_label:       { bsonType: "string", maxLength: 32 },
                fusion_type:         { enum: ["concat", "gated"] },
                embedding_dimension: { bsonType: "int", minimum: 1 },
                segment_length:      { bsonType: "int", minimum: 1 },
                training_corpus:     { bsonType: "string", maxLength: 16 },
                holdout_accuracy:    { bsonType: "decimal", minimum: 0, maximum: 1 },
                deployed_on:         { bsonType: "date" }
              }
            },
            top_genre: {
              bsonType: "object",
              required: ["genre_id", "name"],
              properties: {
                genre_id:    { bsonType: "int", minimum: 0, maximum: 9 },
                name:        { bsonType: "string", maxLength: 9 },
                description: { bsonType: ["string", "null"], maxLength: 80 }
              }
            },
            top_probability:   { bsonType: "decimal", minimum: 0, maximum: 1 },
            posterior_entropy: { bsonType: "decimal", minimum: 0, maximum: 1 },
            model_divergence:  { bsonType: ["decimal", "null"], minimum: 0, maximum: 1 },
            segment_variance:  { bsonType: ["decimal", "null"], minimum: 0, maximum: 0.25 },
            scored_on:         { bsonType: "date" },
            probabilities: {
              bsonType: "array",
              minItems: 10, maxItems: 10,
              items: {
                bsonType: "object",
                required: ["genre", "probability"],
                properties: {
                  genre: {
                    bsonType: "object",
                    required: ["genre_id", "name"],
                    properties: {
                      genre_id:    { bsonType: "int", minimum: 0, maximum: 9 },
                      name:        { bsonType: "string", maxLength: 9 },
                      description: { bsonType: ["string", "null"], maxLength: 80 }
                    }
                  },
                  probability: { bsonType: "decimal", minimum: 0, maximum: 1 }
                }
              }
            }
          }
        }
      }
    }
  } },
  validationLevel: "strict",
  validationAction: "error"
});

// Load the catalogue: the 15 Project 1 recordings, each written once with its
// artist and all of its scores, the way the ingest service writes a track after
// scoring (UC-04, UC-11). Reference rows that no track uses drop out: artist 1049
// (no uploads yet) and scoring model 3 (beardown_rrm_cfg17, never scored a track).
db.tracks.insertMany(
[
  {
    "_id": 4817,
    "title": "Low Tide Signal",
    "duration": 214,
    "release_date": ISODate("2026-04-02T00:00:00Z"),
    "audio_checksum": BinData(0, "vWddSDY9qv3O9SVSq9mNIwKuNMWKauvjKhOr9KFO2LQ="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1042,
      "stage_name": "Velvet Static",
      "country": "US",
      "joined_date": ISODate("2026-03-14T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00400"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 1,
          "version_label": "beardown",
          "fusion_type": "gated",
          "embedding_dimension": 512,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7000"),
          "deployed_on": ISODate("2026-01-12T00:00:00Z")
        },
        "top_genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
        "top_probability": NumberDecimal("0.5438"),
        "posterior_entropy": NumberDecimal("0.4908"),
        "model_divergence": NumberDecimal("0.0124"),
        "segment_variance": NumberDecimal("0.0243"),
        "scored_on": ISODate("2026-03-15T21:31:57Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0482")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0252")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0087")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0035")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.3426")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.5438")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0044")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0039")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0164")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0033")
          }
        ]
      },
      {
        "model": {
          "model_id": 2,
          "version_label": "beardown_rrm_cfg12",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.6800"),
          "deployed_on": ISODate("2026-02-16T00:00:00Z")
        },
        "top_genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
        "top_probability": NumberDecimal("0.6131"),
        "posterior_entropy": NumberDecimal("0.4421"),
        "model_divergence": NumberDecimal("0.0103"),
        "segment_variance": NumberDecimal("0.0058"),
        "scored_on": ISODate("2026-04-03T14:02:14Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0563")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0111")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0101")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0025")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.2898")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.6131")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0040")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0022")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0107")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0002")
          }
        ]
      },
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
        "top_probability": NumberDecimal("0.6002"),
        "posterior_entropy": NumberDecimal("0.4843"),
        "model_divergence": NumberDecimal("0.0156"),
        "segment_variance": NumberDecimal("0.0289"),
        "scored_on": ISODate("2026-04-05T16:12:38Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0469")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0126")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0065")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0115")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.2859")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.6002")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0047")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0149")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0087")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0081")
          }
        ]
      },
      {
        "model": {
          "model_id": 5,
          "version_label": "beardown_3sec",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 3,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7887"),
          "deployed_on": ISODate("2026-06-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
        "top_probability": NumberDecimal("0.5800"),
        "posterior_entropy": NumberDecimal("0.4619"),
        "model_divergence": NumberDecimal("0.0198"),
        "segment_variance": NumberDecimal("0.0051"),
        "scored_on": ISODate("2026-07-01T09:14:52Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0949")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0285")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0085")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0026")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.2843")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.5800")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0008")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0002")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0001")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0001")
          }
        ]
      }
    ]
  },
  {
    "_id": 4818,
    "title": "Copper Lanterns",
    "duration": 187,
    "release_date": ISODate("2026-04-20T00:00:00Z"),
    "audio_checksum": BinData(0, "WYPFAqfccp3hMJ2zRyEUySjpDi5xJ57bkKMnmKMJGIQ="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1042,
      "stage_name": "Velvet Static",
      "country": "US",
      "joined_date": ISODate("2026-03-14T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00400"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 1,
          "version_label": "beardown",
          "fusion_type": "gated",
          "embedding_dimension": 512,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7000"),
          "deployed_on": ISODate("2026-01-12T00:00:00Z")
        },
        "top_genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
        "top_probability": NumberDecimal("0.4819"),
        "posterior_entropy": NumberDecimal("0.5463"),
        "model_divergence": NumberDecimal("0.0283"),
        "segment_variance": NumberDecimal("0.0111"),
        "scored_on": ISODate("2026-03-15T18:53:49Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.3774")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0133")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0211")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0146")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0132")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.4819")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0490")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0036")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0131")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0128")
          }
        ]
      },
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
        "top_probability": NumberDecimal("0.5077"),
        "posterior_entropy": NumberDecimal("0.4628"),
        "model_divergence": NumberDecimal("0.0283"),
        "segment_variance": NumberDecimal("0.0109"),
        "scored_on": ISODate("2026-04-26T10:47:01Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.5077")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0119")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0089")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0060")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0144")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.4133")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0049")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0058")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0195")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0076")
          }
        ]
      }
    ]
  },
  {
    "_id": 4819,
    "title": "Glass Meridian",
    "duration": 241,
    "release_date": ISODate("2026-02-25T00:00:00Z"),
    "audio_checksum": BinData(0, "ng2t1RrPsr/P3OENY1Qtb2yLg9/M9ftgLKRqVEGQkOA="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1043,
      "stage_name": "Mara Quell",
      "country": "GB",
      "joined_date": ISODate("2026-01-20T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00350"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 1,
          "version_label": "beardown",
          "fusion_type": "gated",
          "embedding_dimension": 512,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7000"),
          "deployed_on": ISODate("2026-01-12T00:00:00Z")
        },
        "top_genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
        "top_probability": NumberDecimal("0.4890"),
        "posterior_entropy": NumberDecimal("0.5310"),
        "model_divergence": NumberDecimal("0.0452"),
        "segment_variance": NumberDecimal("0.0105"),
        "scored_on": ISODate("2026-01-21T00:20:40Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0279")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.4890")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0498")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0028")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0015")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0111")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0226")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.3745")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0136")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0072")
          }
        ]
      },
      {
        "model": {
          "model_id": 2,
          "version_label": "beardown_rrm_cfg12",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.6800"),
          "deployed_on": ISODate("2026-02-16T00:00:00Z")
        },
        "top_genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
        "top_probability": NumberDecimal("0.5562"),
        "posterior_entropy": NumberDecimal("0.4114"),
        "model_divergence": NumberDecimal("0.0452"),
        "segment_variance": NumberDecimal("0.0233"),
        "scored_on": ISODate("2026-03-01T10:35:49Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0010")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.5562")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0024")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0026")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0150")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0090")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0086")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.3888")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0008")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0156")
          }
        ]
      }
    ]
  },
  {
    "_id": 4820,
    "title": "Second Weather",
    "duration": 199,
    "release_date": ISODate("2026-03-30T00:00:00Z"),
    "audio_checksum": BinData(0, "lXxwFJ4SmdX4D9BmLQ/kQd6i8s86eU8BcjZJgA/3lXg="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1043,
      "stage_name": "Mara Quell",
      "country": "GB",
      "joined_date": ISODate("2026-01-20T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00350"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 2,
          "version_label": "beardown_rrm_cfg12",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.6800"),
          "deployed_on": ISODate("2026-02-16T00:00:00Z")
        },
        "top_genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
        "top_probability": NumberDecimal("0.4357"),
        "posterior_entropy": NumberDecimal("0.5158"),
        "model_divergence": NumberDecimal("0.0386"),
        "segment_variance": NumberDecimal("0.0057"),
        "scored_on": ISODate("2026-02-17T18:45:56Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0218")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0079")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0083")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.4304")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0001")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0231")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0671")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.4357")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0041")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0015")
          }
        ]
      },
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
        "top_probability": NumberDecimal("0.4671"),
        "posterior_entropy": NumberDecimal("0.5621"),
        "model_divergence": NumberDecimal("0.0386"),
        "segment_variance": NumberDecimal("0.0256"),
        "scored_on": ISODate("2026-03-31T19:48:26Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0136")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0156")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0643")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.3764")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0092")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0129")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0210")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.4671")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0129")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0070")
          }
        ]
      }
    ]
  },
  {
    "_id": 4821,
    "title": "Cathedral Static",
    "duration": 312,
    "release_date": ISODate("2026-03-01T00:00:00Z"),
    "audio_checksum": BinData(0, "JVUEDUxQ/dJjbI/VgaPYmUXdv3ZqHP0j0cTkpqP01Lg="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1044,
      "stage_name": "Low Orbit Choir",
      "country": "CA",
      "joined_date": ISODate("2026-02-03T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00380"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 1,
          "version_label": "beardown",
          "fusion_type": "gated",
          "embedding_dimension": 512,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7000"),
          "deployed_on": ISODate("2026-01-12T00:00:00Z")
        },
        "top_genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
        "top_probability": NumberDecimal("0.4799"),
        "posterior_entropy": NumberDecimal("0.5700"),
        "model_divergence": NumberDecimal("0.1025"),
        "segment_variance": NumberDecimal("0.0081"),
        "scored_on": ISODate("2026-02-04T18:53:48Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0039")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.3612")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0435")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0220")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0304")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0238")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.4799")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0072")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0129")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0152")
          }
        ]
      },
      {
        "model": {
          "model_id": 2,
          "version_label": "beardown_rrm_cfg12",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.6800"),
          "deployed_on": ISODate("2026-02-16T00:00:00Z")
        },
        "top_genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
        "top_probability": NumberDecimal("0.5556"),
        "posterior_entropy": NumberDecimal("0.4998"),
        "model_divergence": NumberDecimal("0.1025"),
        "segment_variance": NumberDecimal("0.0288"),
        "scored_on": ISODate("2026-03-06T16:35:42Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0110")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.5556")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0034")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0018")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0107")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0003")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.2865")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0016")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.1063")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0228")
          }
        ]
      }
    ]
  },
  {
    "_id": 4822,
    "title": "Hymn for a Server Room",
    "duration": 268,
    "release_date": ISODate("2026-05-15T00:00:00Z"),
    "audio_checksum": BinData(0, "0nbLVd+7rAllxLvm/SJkTkIEAWy5PndLylavXc+mESI="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1044,
      "stage_name": "Low Orbit Choir",
      "country": "CA",
      "joined_date": ISODate("2026-02-03T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00380"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
        "top_probability": NumberDecimal("0.7354"),
        "posterior_entropy": NumberDecimal("0.4455"),
        "model_divergence": NumberDecimal("0.0227"),
        "segment_variance": NumberDecimal("0.0276"),
        "scored_on": ISODate("2026-03-24T10:44:57Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0126")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.7354")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0103")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0092")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0114")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.1269")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0419")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0117")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0264")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0142")
          }
        ]
      },
      {
        "model": {
          "model_id": 5,
          "version_label": "beardown_3sec",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 3,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7887"),
          "deployed_on": ISODate("2026-06-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
        "top_probability": NumberDecimal("0.6804"),
        "posterior_entropy": NumberDecimal("0.5081"),
        "model_divergence": NumberDecimal("0.0227"),
        "segment_variance": NumberDecimal("0.0121"),
        "scored_on": ISODate("2026-06-26T05:51:40Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0158")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.6804")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0146")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0178")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0161")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.1499")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0089")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0168")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0209")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0588")
          }
        ]
      }
    ]
  },
  {
    "_id": 4823,
    "title": "Dust on the Dial",
    "duration": 205,
    "release_date": ISODate("2026-03-18T00:00:00Z"),
    "audio_checksum": BinData(0, "wGWX3gLr1tasAxyygBnkTk5cEs3ix4dpoiT7/RUBwcA="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1045,
      "stage_name": "Tin Harbour",
      "country": "AU",
      "joined_date": ISODate("2026-02-27T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00320"),
      "verified": false
    },
    "scores": [
      {
        "model": {
          "model_id": 2,
          "version_label": "beardown_rrm_cfg12",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.6800"),
          "deployed_on": ISODate("2026-02-16T00:00:00Z")
        },
        "top_genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
        "top_probability": NumberDecimal("0.5153"),
        "posterior_entropy": NumberDecimal("0.5194"),
        "model_divergence": NumberDecimal("0.0423"),
        "segment_variance": NumberDecimal("0.0128"),
        "scored_on": ISODate("2026-02-28T23:04:33Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0196")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0122")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.5153")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0402")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0040")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0264")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0050")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0007")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0196")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.3570")
          }
        ]
      },
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
        "top_probability": NumberDecimal("0.6131"),
        "posterior_entropy": NumberDecimal("0.5065"),
        "model_divergence": NumberDecimal("0.0423"),
        "segment_variance": NumberDecimal("0.0179"),
        "scored_on": ISODate("2026-03-24T15:58:35Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0017")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0350")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.6131")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0189")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0279")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0121")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0236")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0087")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0065")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.2525")
          }
        ]
      }
    ]
  },
  {
    "_id": 4824,
    "title": "Harbour Lights Waltz",
    "duration": 176,
    "release_date": ISODate("2026-05-06T00:00:00Z"),
    "audio_checksum": BinData(0, "Bki1hcbph55slnOrGQkMvfgL6AKPNhNJg80lZgPKX+E="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1045,
      "stage_name": "Tin Harbour",
      "country": "AU",
      "joined_date": ISODate("2026-02-27T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00320"),
      "verified": false
    },
    "scores": [
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
        "top_probability": NumberDecimal("0.7401"),
        "posterior_entropy": NumberDecimal("0.4276"),
        "model_divergence": null,
        "segment_variance": NumberDecimal("0.0089"),
        "scored_on": ISODate("2026-03-24T17:19:44Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.1002")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0053")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.7401")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0131")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0128")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0074")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0006")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0482")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0688")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0035")
          }
        ]
      }
    ]
  },
  {
    "_id": 4825,
    "title": "Marigold Dub",
    "duration": 233,
    "release_date": ISODate("2026-05-01T00:00:00Z"),
    "audio_checksum": BinData(0, "0TqxahU6xf2ACkoQucjYllvA4cTbkYmO/eIF4uzUndw="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1046,
      "stage_name": "Ochre Parade",
      "country": "MX",
      "joined_date": ISODate("2026-04-11T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00360"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 1,
          "version_label": "beardown",
          "fusion_type": "gated",
          "embedding_dimension": 512,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7000"),
          "deployed_on": ISODate("2026-01-12T00:00:00Z")
        },
        "top_genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
        "top_probability": NumberDecimal("0.4964"),
        "posterior_entropy": NumberDecimal("0.6745"),
        "model_divergence": NumberDecimal("0.0454"),
        "segment_variance": NumberDecimal("0.0273"),
        "scored_on": ISODate("2026-04-12T03:12:26Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0140")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0493")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0275")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0261")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.2332")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0261")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0756")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0068")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.4964")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0450")
          }
        ]
      },
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
        "top_probability": NumberDecimal("0.5743"),
        "posterior_entropy": NumberDecimal("0.6107"),
        "model_divergence": NumberDecimal("0.0454"),
        "segment_variance": NumberDecimal("0.0246"),
        "scored_on": ISODate("2026-05-07T22:13:19Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0525")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0054")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0650")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0200")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.1940")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0310")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0310")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0113")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.5743")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0155")
          }
        ]
      }
    ]
  },
  {
    "_id": 4826,
    "title": "Plaza at Noon",
    "duration": 198,
    "release_date": ISODate("2026-06-30T00:00:00Z"),
    "audio_checksum": BinData(0, "hDhfgnZhh8gxCtvCPCj7kexHJkxJE3q7RYGbd+Vwhpg="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1046,
      "stage_name": "Ochre Parade",
      "country": "MX",
      "joined_date": ISODate("2026-04-11T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00360"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
        "top_probability": NumberDecimal("0.4338"),
        "posterior_entropy": NumberDecimal("0.6721"),
        "model_divergence": NumberDecimal("0.0341"),
        "segment_variance": NumberDecimal("0.0180"),
        "scored_on": ISODate("2026-04-12T11:41:13Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0182")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0253")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0362")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.4338")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0731")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0343")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0213")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0224")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.3212")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0142")
          }
        ]
      },
      {
        "model": {
          "model_id": 5,
          "version_label": "beardown_3sec",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 3,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7887"),
          "deployed_on": ISODate("2026-06-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
        "top_probability": NumberDecimal("0.4943"),
        "posterior_entropy": NumberDecimal("0.5503"),
        "model_divergence": NumberDecimal("0.0341"),
        "segment_variance": NumberDecimal("0.0193"),
        "scored_on": ISODate("2026-07-03T17:38:51Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0128")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0301")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0209")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.4943")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0039")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0367")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0108")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0123")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.3632")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0150")
          }
        ]
      }
    ]
  },
  {
    "_id": 4827,
    "title": "Stahlwerk",
    "duration": 254,
    "release_date": ISODate("2026-05-25T00:00:00Z"),
    "audio_checksum": BinData(0, "sgeEJCSQNGrnemjXU4ya7FRIjfe483PE+siDXA+oeM0="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1047,
      "stage_name": "Juno Fleet",
      "country": "DE",
      "joined_date": ISODate("2026-05-02T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00300"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 1,
          "version_label": "beardown",
          "fusion_type": "gated",
          "embedding_dimension": 512,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7000"),
          "deployed_on": ISODate("2026-01-12T00:00:00Z")
        },
        "top_genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
        "top_probability": NumberDecimal("0.6295"),
        "posterior_entropy": NumberDecimal("0.4784"),
        "model_divergence": NumberDecimal("0.0565"),
        "segment_variance": NumberDecimal("0.0117"),
        "scored_on": ISODate("2026-05-03T14:55:16Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0021")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0144")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0013")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0146")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0437")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0116")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.6295")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0293")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0054")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.2481")
          }
        ]
      },
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
        "top_probability": NumberDecimal("0.4514"),
        "posterior_entropy": NumberDecimal("0.5906"),
        "model_divergence": NumberDecimal("0.0565"),
        "segment_variance": NumberDecimal("0.0072"),
        "scored_on": ISODate("2026-05-31T03:30:19Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0139")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0268")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0413")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0376")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0533")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0051")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.4514")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0016")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0054")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.3636")
          }
        ]
      }
    ]
  },
  {
    "_id": 4828,
    "title": "Afterimage Club",
    "duration": 221,
    "release_date": ISODate("2026-07-10T00:00:00Z"),
    "audio_checksum": BinData(0, "iwPyVc5TLmh7TRRmknN/ITWu8bKqu3yNvjrwNJ77S3c="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1047,
      "stage_name": "Juno Fleet",
      "country": "DE",
      "joined_date": ISODate("2026-05-02T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00300"),
      "verified": true
    },
    "scores": [
      {
        "model": {
          "model_id": 2,
          "version_label": "beardown_rrm_cfg12",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.6800"),
          "deployed_on": ISODate("2026-02-16T00:00:00Z")
        },
        "top_genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
        "top_probability": NumberDecimal("0.4461"),
        "posterior_entropy": NumberDecimal("0.5261"),
        "model_divergence": NumberDecimal("0.0421"),
        "segment_variance": NumberDecimal("0.0054"),
        "scored_on": ISODate("2026-05-03T13:59:30Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0281")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0040")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0070")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.4273")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0049")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0419")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0083")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.4461")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0211")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0113")
          }
        ]
      },
      {
        "model": {
          "model_id": 5,
          "version_label": "beardown_3sec",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 3,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7887"),
          "deployed_on": ISODate("2026-06-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
        "top_probability": NumberDecimal("0.5516"),
        "posterior_entropy": NumberDecimal("0.5417"),
        "model_divergence": NumberDecimal("0.0421"),
        "segment_variance": NumberDecimal("0.0246"),
        "scored_on": ISODate("2026-07-15T10:06:28Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.0181")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0059")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0149")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.5516")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0417")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0177")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0197")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.3023")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0034")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.0247")
          }
        ]
      }
    ]
  },
  {
    "_id": 4829,
    "title": "Tapeworm Blues",
    "duration": 189,
    "release_date": ISODate("2026-06-05T00:00:00Z"),
    "audio_checksum": BinData(0, "T5/zetlXc9zWyt7OFZ9OsYewEQ47fwVrAbnMyUdzrpA="),
    "ingest_status": "scored",
    "artist": {
      "artist_id": 1048,
      "stage_name": "Saltmarsh Tapes",
      "country": null,
      "joined_date": ISODate("2026-05-19T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00300"),
      "verified": false
    },
    "scores": [
      {
        "model": {
          "model_id": 2,
          "version_label": "beardown_rrm_cfg12",
          "fusion_type": "concat",
          "embedding_dimension": 384,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.6800"),
          "deployed_on": ISODate("2026-02-16T00:00:00Z")
        },
        "top_genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
        "top_probability": NumberDecimal("0.4947"),
        "posterior_entropy": NumberDecimal("0.5220"),
        "model_divergence": NumberDecimal("0.0258"),
        "segment_variance": NumberDecimal("0.0265"),
        "scored_on": ISODate("2026-05-20T16:00:44Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.4947")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0310")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0200")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0304")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0032")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0041")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0154")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0001")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0234")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.3777")
          }
        ]
      },
      {
        "model": {
          "model_id": 4,
          "version_label": "beardown_rrm",
          "fusion_type": "concat",
          "embedding_dimension": 768,
          "segment_length": 30,
          "training_corpus": "GTZAN",
          "holdout_accuracy": NumberDecimal("0.7600"),
          "deployed_on": ISODate("2026-03-23T00:00:00Z")
        },
        "top_genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
        "top_probability": NumberDecimal("0.5363"),
        "posterior_entropy": NumberDecimal("0.4989"),
        "model_divergence": NumberDecimal("0.0258"),
        "segment_variance": NumberDecimal("0.0036"),
        "scored_on": ISODate("2026-06-09T19:02:52Z"),
        "probabilities": [
          {
            "genre": { "genre_id": 0, "name": "blues", "description": "Twelve-bar forms, blue notes and call-and-response phrasing" },
            "probability": NumberDecimal("0.5363")
          },
          {
            "genre": { "genre_id": 1, "name": "classical", "description": "Orchestral and chamber writing in the Western art-music tradition" },
            "probability": NumberDecimal("0.0178")
          },
          {
            "genre": { "genre_id": 2, "name": "country", "description": "Narrative songwriting with steel guitar, fiddle and twang" },
            "probability": NumberDecimal("0.0331")
          },
          {
            "genre": { "genre_id": 3, "name": "disco", "description": "Four-on-the-floor dance grooves with lush strings and bass" },
            "probability": NumberDecimal("0.0060")
          },
          {
            "genre": { "genre_id": 4, "name": "hiphop", "description": "Rhythmic vocal delivery over sampled or programmed beats" },
            "probability": NumberDecimal("0.0271")
          },
          {
            "genre": { "genre_id": 5, "name": "jazz", "description": "Swing, improvisation and extended harmony" },
            "probability": NumberDecimal("0.0078")
          },
          {
            "genre": { "genre_id": 6, "name": "metal", "description": "Distorted guitars, heavy drums and aggressive dynamics" },
            "probability": NumberDecimal("0.0097")
          },
          {
            "genre": { "genre_id": 7, "name": "pop", "description": "Hook-driven songs built for broad appeal" },
            "probability": NumberDecimal("0.0051")
          },
          {
            "genre": { "genre_id": 8, "name": "reggae", "description": "Offbeat skank rhythm and prominent bass lines" },
            "probability": NumberDecimal("0.0045")
          },
          {
            "genre": { "genre_id": 9, "name": "rock", "description": "Guitar-led songs with a driving backbeat" },
            "probability": NumberDecimal("0.3526")
          }
        ]
      }
    ]
  },
  {
    "_id": 4830,
    "title": "Brine",
    "duration": 163,
    "release_date": ISODate("2026-09-21T00:00:00Z"),
    "audio_checksum": BinData(0, "fRn1Oh2vQq0M9fWJF3nmZqE3porYkPlTVv3bovjjlBc="),
    "ingest_status": "awaiting scoring",
    "artist": {
      "artist_id": 1048,
      "stage_name": "Saltmarsh Tapes",
      "country": null,
      "joined_date": ISODate("2026-05-19T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00300"),
      "verified": false
    },
    "scores": []
  },
  {
    "_id": 4831,
    "title": "Untitled Loop 7",
    "duration": 48,
    "release_date": ISODate("2026-09-22T00:00:00Z"),
    "audio_checksum": BinData(0, "kmHd+vFRVXxG2KPfuGLQnRluC8ajTPzql7UEGq6dlvc="),
    "ingest_status": "rejected",
    "artist": {
      "artist_id": 1048,
      "stage_name": "Saltmarsh Tapes",
      "country": null,
      "joined_date": ISODate("2026-05-19T00:00:00Z"),
      "payout_rate": NumberDecimal("0.00300"),
      "verified": false
    },
    "scores": []
  }
]
);

// Duplicate-upload guard (UC-04, UC-15): Project 1 kept audio_checksum UNIQUE
// (uq_track_audio_checksum). A unique index keeps that rule, so re-uploading the
// same audio file is refused with E11000 instead of creating a second track.
db.tracks.createIndex({ audio_checksum: 1 }, { unique: true, name: "uq_audio_checksum" });

// Station matching (UC-10, UC-12) looks for scores under one model inside an
// ambiguity window; a compound multikey index on the score's model and entropy
// serves that lookup without scanning every embedded score.
db.tracks.createIndex({ "scores.model.version_label": 1, "scores.posterior_entropy": 1 }, { name: "ix_score_model_entropy" });

// Payouts are grouped by artist (UC-01, UC-02). stage_name was UNIQUE in the
// artist table, but it repeats here (one copy per track), so this index cannot be
// unique; the artist's own key artist_id is indexed instead.
db.tracks.createIndex({ "artist.artist_id": 1 }, { name: "ix_artist_id" });
