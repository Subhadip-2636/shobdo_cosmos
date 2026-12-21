import {
  useEffect,
  useState,
} from "react";

import {
  AlertCircle,
  Award,
  ChevronRight,
  Crown,
  Loader2,
  Medal,
  RefreshCw,
  Sparkles,
  Trophy,
  Users,
} from "lucide-react";

import {
  Link,
} from "react-router-dom";

import {
  getPointsLeaderboard,
} from "../api/points";

import {
  useLanguage,
} from "../Language/LanguageContext";

import SEO
  from "../components/SEO";

import "./Leaderboard.css";


// =========================================================
// CONSTANTS
// =========================================================

const PERIODS = [
  "all_time",
  "monthly",
  "weekly",
];


// =========================================================
// LEADERBOARD
// =========================================================

function Leaderboard() {

  const {
    t,
    language: uiLanguage,
  } = useLanguage();


  const [
    period,
    setPeriod,
  ] = useState("all_time");


  const [
    writers,
    setWriters,
  ] = useState([]);


  const [
    loading,
    setLoading,
  ] = useState(true);


  const [
    error,
    setError,
  ] = useState("");


  const [
    updatedAt,
    setUpdatedAt,
  ] = useState(null);


  // =======================================================
  // TRANSLATION
  // =======================================================

  function translate(
    key,
    fallbackBn,
    fallbackEn,
    fallbackHi = null
  ) {

    try {

      const translated =
        t(key);

      if (
        translated &&
        translated !== key
      ) {
        return translated;
      }

    } catch {

      // Use local fallback.

    }


    if (
      uiLanguage === "bn"
    ) {
      return fallbackBn;
    }


    if (
      uiLanguage === "hi"
    ) {
      return (
        fallbackHi ||
        fallbackEn
      );
    }


    return fallbackEn;

  }


  // =======================================================
  // LABELS
  // =======================================================

  const labels = {

    eyebrow: translate(
      "leaderboard.eyebrow",
      "লেখকদের সম্মাননা",
      "WRITER RECOGNITION",
      "लेखकों का सम्मान"
    ),

    title: translate(
      "leaderboard.title",
      "SHOBDO লিডারবোর্ড",
      "SHOBDO Leaderboard",
      "SHOBDO लीडरबोर्ड"
    ),

    description: translate(
      "leaderboard.description",
      "সৃজনশীলতা, ধারাবাহিকতা এবং প্রকাশিত সাহিত্যের মাধ্যমে অর্জিত পয়েন্টে এগিয়ে থাকা লেখকদের আবিষ্কার করুন।",
      "Discover writers leading the community through creativity, consistency and points earned from published literature.",
      "रचनात्मकता, निरंतरता और प्रकाशित साहित्य से अर्जित अंकों के आधार पर अग्रणी लेखकों को खोजें।"
    ),

    allTime: translate(
      "leaderboard.all_time",
      "সর্বকালীন",
      "All Time",
      "सर्वकालीन"
    ),

    monthly: translate(
      "leaderboard.monthly",
      "এই মাস",
      "Monthly",
      "इस महीने"
    ),

    weekly: translate(
      "leaderboard.weekly",
      "এই সপ্তাহ",
      "Weekly",
      "इस सप्ताह"
    ),

    points: translate(
      "leaderboard.points",
      "পয়েন্ট",
      "Points",
      "अंक"
    ),

    writers: translate(
      "leaderboard.writers",
      "লেখক",
      "Writers",
      "लेखक"
    ),

    rank: translate(
      "leaderboard.rank",
      "স্থান",
      "Rank",
      "स्थान"
    ),

    topWriters: translate(
      "leaderboard.top_writers",
      "শীর্ষ লেখক",
      "Top Writers",
      "शीर्ष लेखक"
    ),

    leaderboard: translate(
      "leaderboard.rankings",
      "র‍্যাঙ্কিং",
      "Rankings",
      "रैंकिंग"
    ),

    loading: translate(
      "leaderboard.loading",
      "লিডারবোর্ড লোড হচ্ছে...",
      "Loading leaderboard...",
      "लीडरबोर्ड लोड हो रहा है..."
    ),

    emptyTitle: translate(
      "leaderboard.empty_title",
      "এখনও কোনো র‍্যাঙ্কিং নেই",
      "No rankings yet",
      "अभी कोई रैंकिंग नहीं है"
    ),

    emptyDescription: translate(
      "leaderboard.empty_description",
      "লেখকরা যোগ্য প্রকাশনার মাধ্যমে পয়েন্ট অর্জন করলে এখানে তাঁদের র‍্যাঙ্কিং দেখা যাবে।",
      "Writer rankings will appear here as eligible publications earn points.",
      "योग्य रचनाओं से अंक अर्जित होने पर लेखकों की रैंकिंग यहां दिखाई देगी।"
    ),

    errorTitle: translate(
      "leaderboard.error_title",
      "লিডারবোর্ড লোড করা যায়নি",
      "Unable to load leaderboard",
      "लीडरबोर्ड लोड नहीं हो सका"
    ),

    errorDescription: translate(
      "leaderboard.error_description",
      "সংযোগে সমস্যা হয়েছে। আবার চেষ্টা করুন।",
      "Something went wrong while loading the rankings. Please try again.",
      "रैंकिंग लोड करते समय समस्या हुई। कृपया फिर कोशिश करें।"
    ),

    retry: translate(
      "leaderboard.retry",
      "আবার চেষ্টা করুন",
      "Try Again",
      "फिर कोशिश करें"
    ),

    first: translate(
      "leaderboard.first",
      "প্রথম",
      "1st Place",
      "प्रथम स्थान"
    ),

    second: translate(
      "leaderboard.second",
      "দ্বিতীয়",
      "2nd Place",
      "द्वितीय स्थान"
    ),

    third: translate(
      "leaderboard.third",
      "তৃতীয়",
      "3rd Place",
      "तृतीय स्थान"
    ),

    updated: translate(
      "leaderboard.updated",
      "সর্বশেষ আপডেট",
      "Last updated",
      "अंतिम अपडेट"
    ),

    viewProfile: translate(
      "leaderboard.view_profile",
      "প্রোফাইল দেখুন",
      "View Profile",
      "प्रोफ़ाइल देखें"
    ),

    noUsername: translate(
      "leaderboard.writer",
      "SHOBDO লেখক",
      "SHOBDO Writer",
      "SHOBDO लेखक"
    ),

  };


  // =======================================================
  // NUMBER FORMATTING
  // =======================================================

  function formatNumber(value) {

    const locale =
      uiLanguage === "bn"
        ? "bn-BD"
        : uiLanguage === "hi"
          ? "hi-IN"
          : "en-IN";

    return new Intl.NumberFormat(
      locale
    ).format(
      Number(value) || 0
    );

  }


  // =======================================================
  // FETCH LEADERBOARD
  // =======================================================

  async function loadLeaderboard(
    signal
  ) {

    setLoading(true);

    setError("");

    try {

      const response =
        await getPointsLeaderboard({
          period,
          signal,
        });


      if (
        !response ||
        response.success !== true
      ) {
        throw new Error(
          response?.message ||
          "Unable to load leaderboard."
        );
      }


      setWriters(
        Array.isArray(
          response.leaderboard
        )
          ? response.leaderboard
          : []
      );


      setUpdatedAt(
        response.updated_at || null
      );

    } catch (err) {

      if (
        err.name === "AbortError" ||
        err.name === "CanceledError"
      ) {
        return;
      }

      setError(
        err.message ||
        "Unable to load leaderboard."
      );

      setWriters([]);

    } finally {

      if (!signal?.aborted) {
        setLoading(false);
      }

    }

  }


  // =======================================================
  // LOAD WHEN PERIOD CHANGES
  // =======================================================

  useEffect(() => {

    const controller =
      new AbortController();

    loadLeaderboard(
      controller.signal
    );

    return () => {
      controller.abort();
    };

  }, [period]);


  // =======================================================
  // TOP WRITERS
  // =======================================================

  const topWriters =
    writers.slice(0, 3);


  const remainingWriters =
    writers.slice(3);


  // =======================================================
  // PODIUM CONFIGURATION
  // =======================================================

  const podiumDetails = {

    0: {
      label: labels.first,
      icon: Crown,
      className: "first",
    },

    1: {
      label: labels.second,
      icon: Medal,
      className: "second",
    },

    2: {
      label: labels.third,
      icon: Award,
      className: "third",
    },

  };


  // =======================================================
  // WRITER AVATAR
  // =======================================================

  function getInitials(name) {

    return String(name || "S")
      .trim()
      .split(/\s+/)
      .slice(0, 2)
      .map((part) => part.charAt(0))
      .join("")
      .toUpperCase();

  }


  function WriterAvatar({
    writer,
    large = false,
  }) {

    return (

      <div
        className={
          large
            ? "leaderboard-avatar leaderboard-avatar-large"
            : "leaderboard-avatar"
        }
      >

        {writer.avatar_url ? (

          <img
            src={writer.avatar_url}
            alt={writer.name || labels.noUsername}
            loading="lazy"
          />

        ) : (

          <span>
            {getInitials(writer.name)}
          </span>

        )}

      </div>

    );

  }


  // =======================================================
  // SEO
  // =======================================================

  const seoTitle =
    `${labels.title} | SHOBDO`;


  const seoDescription =
    labels.description;


  // =======================================================
  // RENDER
  // =======================================================

  return (

    <div className="leaderboard-page">

      <SEO
        title={seoTitle}
        description={seoDescription}
        path="/leaderboard"
      />


      <div className="leaderboard-shell">


        {/* =================================================
            HERO
        ================================================= */}

        <section className="leaderboard-hero">

          <div className="leaderboard-eyebrow">

            <Sparkles
              size={14}
            />

            {labels.eyebrow}

          </div>


          <h1>
            {labels.title}
          </h1>


          <p>
            {labels.description}
          </p>


          <div className="leaderboard-hero-decoration">

            <Trophy
              size={100}
              strokeWidth={0.8}
            />

          </div>

        </section>


        {/* =================================================
            PERIOD SELECTOR
        ================================================= */}

        <section
          className="leaderboard-periods"
          aria-label="Leaderboard period"
        >

          {PERIODS.map((item) => {

            const periodLabel = {

              all_time: labels.allTime,
              monthly: labels.monthly,
              weekly: labels.weekly,

            }[item];


            return (

              <button
                key={item}
                type="button"
                className={
                  period === item
                    ? "leaderboard-period active"
                    : "leaderboard-period"
                }
                onClick={() => setPeriod(item)}
                aria-pressed={period === item}
              >

                {periodLabel}

              </button>

            );

          })}

        </section>


        {/* =================================================
            LOADING
        ================================================= */}

        {loading && (

          <div className="leaderboard-state">

            <Loader2
              size={30}
              className="leaderboard-spin"
            />

            <p>
              {labels.loading}
            </p>

          </div>

        )}


        {/* =================================================
            ERROR
        ================================================= */}

        {!loading && error && (

          <div className="leaderboard-state leaderboard-error">

            <AlertCircle
              size={34}
            />

            <h2>
              {labels.errorTitle}
            </h2>

            <p>
              {labels.errorDescription}
            </p>

            <button
              type="button"
              onClick={() => {
                const controller =
                  new AbortController();

                loadLeaderboard(
                  controller.signal
                );
              }}
            >

              <RefreshCw
                size={14}
              />

              {labels.retry}

            </button>

          </div>

        )}


        {/* =================================================
            EMPTY
        ================================================= */}

        {!loading &&
          !error &&
          writers.length === 0 && (

            <div className="leaderboard-state">

              <Trophy
                size={42}
              />

              <h2>
                {labels.emptyTitle}
              </h2>

              <p>
                {labels.emptyDescription}
              </p>

            </div>

          )}


        {/* =================================================
            LEADERBOARD CONTENT
        ================================================= */}

        {!loading &&
          !error &&
          writers.length > 0 && (

            <>

              {/* ===========================================
                  SUMMARY
              =========================================== */}

              <div className="leaderboard-summary">

                <div>

                  <Users
                    size={17}
                  />

                  <span>
                    {formatNumber(writers.length)}
                    {" "}
                    {labels.writers}
                  </span>

                </div>


                {updatedAt && (

                  <span className="leaderboard-updated">

                    {labels.updated}
                    {" "}
                    {new Date(
                      updatedAt
                    ).toLocaleString(
                      uiLanguage === "bn"
                        ? "bn-BD"
                        : uiLanguage === "hi"
                          ? "hi-IN"
                          : "en-IN",
                      {
                        dateStyle: "medium",
                        timeStyle: "short",
                      }
                    )}

                  </span>

                )}

              </div>


              {/* ===========================================
                  TOP THREE
              =========================================== */}

              {topWriters.length > 0 && (

                <section className="leaderboard-podium-section">

                  <h2 className="leaderboard-section-title">

                    <Trophy
                      size={19}
                    />

                    {labels.topWriters}

                  </h2>


                  <div className="leaderboard-podium">

                    {topWriters.map(
                      (writer, index) => {

                        const detail =
                          podiumDetails[index];

                        const PodiumIcon =
                          detail.icon;


                        return (

                          <Link
                            key={writer.user_id}
                            to={`/users/${writer.user_id}`}
                            className={
                              `leaderboard-podium-card leaderboard-${detail.className}`
                            }
                          >

                            <div className="leaderboard-podium-icon">

                              <PodiumIcon
                                size={21}
                              />

                            </div>


                            <span className="leaderboard-podium-rank">

                              {detail.label}

                            </span>


                            <WriterAvatar
                              writer={writer}
                              large
                            />


                            <strong className="leaderboard-writer-name">

                              {writer.name ||
                                labels.noUsername}

                            </strong>


                            {writer.username && (

                              <span className="leaderboard-username">

                                @{writer.username}

                              </span>

                            )}


                            <div className="leaderboard-podium-points">

                              <Trophy
                                size={14}
                              />

                              <strong>
                                {formatNumber(writer.points)}
                              </strong>

                              <span>
                                {labels.points}
                              </span>

                            </div>


                            <ChevronRight
                              size={15}
                              className="leaderboard-profile-arrow"
                            />

                          </Link>

                        );

                      }
                    )}

                  </div>

                </section>

              )}


              {/* ===========================================
                  REMAINING RANKINGS
              =========================================== */}

              {remainingWriters.length > 0 && (

                <section className="leaderboard-rankings">

                  <h2 className="leaderboard-section-title">

                    <Award
                      size={19}
                    />

                    {labels.leaderboard}

                  </h2>


                  <div className="leaderboard-list">

                    {remainingWriters.map(
                      (writer) => (

                        <Link
                          key={writer.user_id}
                          to={`/users/${writer.user_id}`}
                          className="leaderboard-row"
                        >

                          <div className="leaderboard-row-rank">

                            {formatNumber(
                              writer.rank
                            )}

                          </div>


                          <WriterAvatar
                            writer={writer}
                          />


                          <div className="leaderboard-row-info">

                            <strong>
                              {writer.name ||
                                labels.noUsername}
                            </strong>

                            {writer.username && (

                              <span>
                                @{writer.username}
                              </span>

                            )}

                          </div>


                          <div className="leaderboard-row-points">

                            <Trophy
                              size={14}
                            />

                            <strong>
                              {formatNumber(
                                writer.points
                              )}
                            </strong>

                            <span>
                              {labels.points}
                            </span>

                          </div>


                          <ChevronRight
                            size={17}
                            className="leaderboard-row-arrow"
                          />

                        </Link>

                      )
                    )}

                  </div>

                </section>

              )}

            </>

          )}

      </div>

    </div>

  );

}


export default Leaderboard;