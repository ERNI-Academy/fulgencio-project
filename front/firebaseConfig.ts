import { getApps, initializeApp } from "firebase/app";
import { getDatabase } from "firebase/database";

/** Initialize in browser effects/handlers, so server rendering needs no connection. */
export function getFirebaseDatabase() {
  const databaseURL = process.env.NEXT_PUBLIC_FIREBASE_DATABASE_URL;
  if (!databaseURL) throw new Error("Firebase database URL is not configured.");
  const app =
    getApps()[0] ||
    initializeApp({
      apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY || "",
      authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN || "",
      databaseURL,
      projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID || "",
      appId: process.env.NEXT_PUBLIC_FIREBASE_APP_ID || "",
    });
  return getDatabase(app);
}
