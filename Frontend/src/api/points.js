/**
 * SHOBDO — Points API
 *
 * Compatible with:
 * - React + Vite
 * - Flask JWT authentication
 * - SHOBDO Points API
 */

const DEFAULT_API_URL = "http://127.0.0.1:5000";
const TOKEN_KEY = "shobdo_token";
const REQUEST_TIMEOUT_MS = 20000;

// ---------------------------------------------------------
// API CONFIGURATION
// ---------------------------------------------------------

function normalizeApiUrl(value) {
  const raw = String(value || DEFAULT_API_URL)
    .trim()
    .replace(/\/+$/, "");

  if (!/^https?:\/\/[^/\s]+/i.test(raw)) {
    throw new Error(
      "Invalid SHOBDO API URL. Check VITE_API_URL."
    );
  }

  return /\/api$/i.test(raw)
    ? raw
    : `${raw}/api`;
}

const API_URL = normalizeApiUrl(
  import.meta.env.VITE_API_URL
);

// ---------------------------------------------------------
// AUTHENTICATION
// ---------------------------------------------------------

function getAuthHeaders() {
  const headers = {
    Accept: "application/json",
    "Content-Type": "application/json",
  };

  try {
    const token = localStorage.getItem(TOKEN_KEY);

    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  } catch {
    // The request will receive the backend's auth response.
  }

  return headers;
}

// ---------------------------------------------------------
// INPUT VALIDATION
// ---------------------------------------------------------

function positiveInteger(value, name) {
  const number = Number(value);

  if (
    !Number.isSafeInteger(number) ||
    number <= 0
  ) {
    throw new Error(
      `${name} must be a positive integer.`
    );
  }

  return number;
}

// ---------------------------------------------------------
// COMMON REQUEST HANDLER
// ---------------------------------------------------------

async function pointsRequest(
  endpoint,
  { signal } = {}
) {
  const controller = new AbortController();

  const timeoutId = setTimeout(() => {
    controller.abort();
  }, REQUEST_TIMEOUT_MS);

  const abortFromCaller = () => {
    controller.abort();
  };

  if (signal?.aborted) {
    controller.abort();
  } else {
    signal?.addEventListener(
      "abort",
      abortFromCaller,
      { once: true }
    );
  }

  try {
    const response = await fetch(
      `${API_URL}/points${endpoint}`,
      {
        method: "GET",
        headers: getAuthHeaders(),
        signal: controller.signal,
        cache: "no-store",
      }
    );

    const contentType =
      response.headers.get("content-type") || "";

    let data = null;

    if (contentType.includes("application/json")) {
      try {
        data = await response.json();
      } catch {
        data = null;
      }
    }

    if (!response.ok) {
      const error = new Error(
        data?.message ||
        data?.error ||
        `Points request failed (${response.status}).`
      );

      error.status = response.status;
      error.data = data;

      if (response.status === 401) {
        error.code = "AUTH_REQUIRED";
      }

      if (response.status === 403) {
        error.code = "ACCESS_DENIED";
      }

      throw error;
    }

    if (!data || typeof data !== "object") {
      throw new Error(
        "Invalid response from SHOBDO Points API."
      );
    }

    return data;
  } catch (error) {
    if (
      controller.signal.aborted &&
      !signal?.aborted
    ) {
      const timeoutError = new Error(
        "The Points request timed out."
      );

      timeoutError.code = "REQUEST_TIMEOUT";
      throw timeoutError;
    }

    if (
      error instanceof TypeError &&
      !error.status
    ) {
      const networkError = new Error(
        "Unable to connect to SHOBDO. Check your connection."
      );

      networkError.code = "NETWORK_ERROR";
      throw networkError;
    }

    throw error;
  } finally {
    clearTimeout(timeoutId);

    signal?.removeEventListener(
      "abort",
      abortFromCaller
    );
  }
}

// ---------------------------------------------------------
// GET POINTS SUMMARY
//
// GET /api/points
// ---------------------------------------------------------

export async function getPointsSummary({
  signal,
} = {}) {
  return pointsRequest("", { signal });
}

// ---------------------------------------------------------
// GET POINT TRANSACTION HISTORY
//
// GET /api/points/transactions
// ---------------------------------------------------------

export async function getPointTransactions({
  page = 1,
  perPage = 20,
  signal,
} = {}) {
  const safePage = positiveInteger(
    page,
    "Page"
  );

  const safePerPage = Math.min(
    positiveInteger(perPage, "Per-page limit"),
    100
  );

  const params = new URLSearchParams({
    page: String(safePage),
    per_page: String(safePerPage),
  });

  return pointsRequest(
    `/transactions?${params.toString()}`,
    { signal }
  );
}

// ---------------------------------------------------------
// GET POINTS LEADERBOARD
//
// GET /api/points/leaderboard
// ---------------------------------------------------------

export async function getPointsLeaderboard({
  period = "all_time",
  signal,
} = {}) {
  const validPeriods = [
    "all_time",
    "monthly",
    "weekly",
  ];

  if (!validPeriods.includes(period)) {
    throw new Error(
      "Invalid leaderboard period."
    );
  }

  const params = new URLSearchParams({
    period,
  });

  return pointsRequest(
    `/leaderboard?${params.toString()}`,
    { signal }
  );
}

// ---------------------------------------------------------
// DEFAULT EXPORT
// ---------------------------------------------------------

const pointsApi = {
  getPointsSummary,
  getPointTransactions,
  getPointsLeaderboard,
};

export default pointsApi;
