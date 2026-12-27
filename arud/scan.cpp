// Prosodic transcription adapted from iEasyBooks Poetry Kitab (2026, MIT).
// See ../third_party/poetry-kitab/LICENSE. Diagnostic matching and output by CrispStrobe.
#include <algorithm>
#include <codecvt>
#include <iostream>
#include <locale>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <vector>

namespace arud {
using Text = std::u32string;
using std::string;
struct Pattern { const char *form, *name, *bits, *feet; };
#include "patterns.inc"

static bool one(char32_t x, const char32_t *s) {
    return x && std::char_traits<char32_t>::find(s, std::char_traits<char32_t>::length(s), x);
}
struct Token {
    char32_t c, v = 0;
    bool doubled = false, dagger = false;
    bool plain() const { return !v && !doubled && !dagger; }
    bool vowel() const { return !doubled && !dagger && one(v, U"َُِ"); }
    bool quiet() const { return plain() || (v == U'ْ' && !doubled && !dagger); }
    bool alif() const { return one(c, U"اى"); }
    bool article() const { return plain() || (vowel() && v != U'ُ'); }
    bool lengthening() const { return quiet() || (!doubled && !dagger && one(v, U"ًَ")); }
};
using Word = std::vector<Token>;

static bool wasl(const Word &w, size_t i = 0) {
    if (i+1 >= w.size() || w[i].c != U'ا') return false;
    if (w[i+1].c == U'ل' && w[i].article()) return true;
    if (!(w[i].plain() || w[i].vowel()) || i+2 >= w.size() || w[i+1].alif()) return false;
    if (w[i+1].doubled || (w[i+1].quiet() && w[i+1].v)) return true;
    return w[i+1].plain() && !(w[i+2].alif() && w[i+2].lengthening()) &&
           !(one(w[i+2].c, U"وي") && w[i+2].plain());
}

static string transcribe(const Word &w, bool first, bool last, bool next) {
    const int n = int(w.size());
    if (!n) return {};
    Text s;
    for (auto &t : w) s += t.c;
    const auto &end = w.back();
    if (s == U"الله" || s == U"بالله" || s == U"والله" || s == U"فالله" || s == U"تالله")
        return string(n == 5 || first ? "1" : "") + "010" +
            (end.vowel() ? (last ? "10" : "1") : (end.quiet() ? "0" : "1"));
    if (s == U"لله" || s == U"ولله" || s == U"فلله")
        return string(n == 4 ? "1" : "") + "1010" + (end.vowel() ? (last ? "10" : "1") : "0");
    if (n == 3 && one(s[0], U"وفل") && s[1] == U'ه' && one(s[2], U"وي"))
        return !last ? "101" : (end.quiet() ? "100" : "1010");
    if (!last && (s == U"أنا" || s == U"وأنا" || s == U"فأنا")) return n == 4 ? "111" : "11";
    if (relatives.count(s)) {
        const int offset = s[0] == U'ا' || s.substr(0,2) == U"لل" ? 2 : 3;
        return (s[0] == U'ا' && !first ? "01" : "101") +
            transcribe(Word(w.begin()+offset, w.end()), false, last, next);
    }
    std::map<int, char> change;
    if (special.count(s)) change = special.at(s);
    else if (n >= 4 && one(s[0], U"وفبكل") && special.count(s.substr(1)))
        for (auto p : special.at(s.substr(1))) change[p.first + 1] = p.second;

    int lam = -1, skip = -1, prefix = 0;
    for (int i = 0; i < 3 && i+2 < n; ++i) {
        if (i == 1 && !one(s[0], U"وفبكأ")) continue;
        if (i == 2 && !(one(s[0], U"وف") && one(s[1], U"بك"))) continue;
        if (s[i] == U'ا' && s[i+1] == U'ل' && w[i].article()) {
            lam = i + 1; skip = prefix = i; break;
        }
        if (i < 2 && (!i || one(s[0], U"وف")) && s[i] == U'ل' && w[i].vowel() &&
            w[i].v == U'ِ' && s[i+1] == U'ل' && w[i+1].quiet()) {
            lam = prefix = i+1; break;
        }
    }
    if (lam < 0) {
        if (n >= 3 && wasl(w)) skip = 0;
        else if (n >= 4 && one(s[0], U"وفلبك") && w[0].vowel() && wasl(w,1)) skip = 1;
    }
    auto madd = [&](int j) {
        if (j <= 0 || j >= n || j == skip) return false;
        auto t = w[j];
        if (t.alif()) return !(t.c == U'ا' && j == n-1 && s[j-1] == U'و') &&
                              t.lengthening() && t.v != U'ً';
        if (!one(t.c, U"وي") || !t.plain() || change[j] == '-') return false;
        if (j+1 == n) return true;
        if (t.c == U'و' && s[j+1] == U'ا' && j+2 == n && end.plain()) return true;
        if (w[j+1].alif() && w[j+1].lengthening()) return false;
        if (one(s[j+1], U"وي") && w[j+1].plain())
            return j+2 < n && w[j+2].alif() && w[j+2].lengthening();
        return true;
    };
    string bits;
    for (int i = 0; i < n; ++i) {
        auto t = w[i];
        if (change[i] == '-') continue;
        if (i < prefix) { bits += '1'; continue; }
        if (i == skip) { if (!i && first) bits += '1'; continue; }
        if (i == lam) { bits += '0'; continue; }
        if (i && i == n-1 && t.alif() && !t.doubled) {
            if (!t.v && ((t.c == U'ا' && s[i-1] == U'و') || w[i-1].v == U'ً')) continue;
            if (t.v == U'ً') { bits += next ? '1' : '0'; continue; }
        }
        bool plural = i == n-2 && t.c == U'و' && end.c == U'ا' && end.plain();
        if (next && (i == n-1 || plural) && madd(i)) continue;
        if (t.c == U'آ') { bits += "10"; continue; }
        bool sun = lam >= 0 && i == lam+1 && one(t.c,U"تثدذرزسشصضطظلن");
        if (t.alif() && t.v == U'َ' && madd(i)) { bits += '0'; continue; }
        bool before = next && (i == n-1 || (i == n-2 && end.alif() && end.plain() && t.v == U'ً'));
        bool hidden = t.dagger || change[i] == '+';
        if (t.doubled && !sun) bits += '0';
        if (one(t.v,U"ًٌٍ")) bits += before ? "11" : "10";
        else if (t.doubled || one(t.v, U"َُِ")) bits += '1';
        else if (t.v == U'ْ') bits += before ? '1' : '0';
        else if (hidden) bits += '1';
        else if (madd(i)) bits += '0';
        else if (madd(i+1) || (i == n-2 && end.alif() && end.v == U'ً') ||
                 (i+1<n && w[i+1].doubled) || (i+1<n && madd(i-1)) || (before && !t.alif()))
            bits += '1';
        else bits += '0';
        if (hidden && !(next && i == n-1)) bits += '0';
    }
    if (!last && !next && n >= 2 && end.vowel()) {
        if (end.c == U'ه' && end.v != U'َ' && bits.size() >= 2 && bits.substr(bits.size()-2) == "11")
            bits += '0';
        if (end.c == U'م' && end.v == U'ُ' && one(s[n-2], U"هكت") && !bits.empty() && bits.back() == '1')
            bits += '0';
    }
    if (last && !bits.empty() && bits.back() == '1') bits += '0';
    return bits;
}

using Codec = std::wstring_convert<std::codecvt_utf8<char32_t>, char32_t>;
struct Half {
    string bits, tail;
    std::map<string, string> accepted;
    bool vocalized = false;
};

static Half analyze(const string &input) {
    std::vector<Word> words;
    bool start = true;
    Half out;
    for (char32_t c : Codec().from_bytes(input)) {
        if (one(c, U" \t\r\n\u00a0")) { start = true; continue; }
        if (c == U'ٱ') c = U'ا';
        if ((c >= 0x621 && c <= 0x63a) || (c >= 0x641 && c <= 0x64a)) {
            if (start) words.emplace_back();
            words.back().push_back({c});
            start = false;
        } else if (!start) {
            Token &t = words.back().back();
            if (c == U'ّ') t.doubled = true;
            else if (c == U'ٰ') t.dagger = true;
            else if (one(c, U"ًٌٍَُِْ")) { t.v = c; out.vocalized = true; }
        }
    }
    if (words.empty()) return out;
    const auto &last = words.back();
    Text suffix;
    for (const auto &t : last) suffix += t.c;
    out.tail = Codec().to_bytes(suffix.substr(suffix.size() > 3 ? suffix.size()-3 : 0));
    for (size_t i = 0; i < words.size(); ++i)
        out.bits += transcribe(words[i], i == 0, i+1 == words.size(),
                               i+1 < words.size() && wasl(words[i+1]));
    auto collect = [&](const string &bits) {
        for (const auto &p : patterns)
            if (p.bits == bits) out.accepted.emplace(p.form, p.feet);
    };
    collect(out.bits);
    // Pausal pronunciation of a final vocalized pronominal ha.
    const auto &h = last.back();
    if (out.accepted.empty() && last.size() >= 2 && h.c == U'ه' && h.vowel() &&
        h.v != U'َ' && out.bits.size() >= 2 && out.bits.substr(out.bits.size()-2) == "10")
        collect(out.bits.substr(0, out.bits.size()-2) + "0");
    return out;
}

// A repair is a cue for editorial review. It can never make a line pass.
static int one_edit(const string &a, const string &b) {
    if (a == b || a.size()+1 < b.size() || b.size()+1 < a.size()) return -1;
    size_t i = 0;
    while (i < a.size() && i < b.size() && a[i] == b[i]) ++i;
    if (a.substr(i + (a.size() >= b.size())) == b.substr(i + (b.size() >= a.size())))
        return int(i)+1;
    return -1;
}

static string scan(const string &left, const string &right) {
    auto a = analyze(left), b = analyze(right);
    if (!a.vocalized || !b.vocalized) return R"({"status":"needs_vowels"})";
    std::ostringstream result, matches, edits;
    std::set<string> done;
    for (auto &p : patterns) {
        if (!done.insert(p.form).second) continue;
        if (a.accepted.count(p.form) && b.accepted.count(p.form)) {
            if (matches.tellp() > 0) matches << ",";
            matches << R"({"form":")" << p.form << R"(","name":")" << p.name
                    << R"(","first":")" << a.accepted.at(p.form)
                    << R"(","second":")" << b.accepted.at(p.form) << R"("})";
        }
    }
    const bool match = matches.tellp() > 0;
    if (!match) {
        for (auto &p : patterns) {
            for (int i = 0; i <= 1; ++i) {
                if (!(i ? a : b).accepted.count(p.form)) continue;
                int at = one_edit((i ? b : a).bits, p.bits);
                if (at < 0) continue;
                if (edits.tellp() > 0) edits << ",";
                edits << R"({"form":")" << p.form << R"(","name":")" << p.name
                      << R"(","half":)" << i+1 << R"(,"position":)" << at
                      << R"(,"pattern":")" << p.feet << R"("})";
            }
        }
    }
    const char *status = match ? "exact" : a.accepted.empty() ?
        (b.accepted.empty() ? "both" : "first") : (b.accepted.empty() ? "second" : "incompatible");
    result << R"({"status":")" << status << R"(","first":")" << a.bits
           << R"(","second":")" << b.bits << R"(","ending":")" << b.tail
           << R"(","matches":[)" << matches.str() << R"(],"review":[)" << edits.str() << "]}";
    return result.str();
}
} // namespace arud

extern "C" const char *arud_scan(const char *left, const char *right) {
    static thread_local std::string result;
    result = arud::scan(left, right);
    return result.c_str();
}

#ifndef __EMSCRIPTEN__
int main() {
    std::string line;
    while (std::getline(std::cin, line)) {
        size_t pos = line.find('#');
        size_t width = 1;
        if (pos == std::string::npos) { pos = line.find("   "); width = 3; }
        if (pos == std::string::npos || line.find('#', pos+1) != std::string::npos) {
            std::cout << R"({"status":"separator"})" << '\n';
            continue;
        }
        try {
            std::cout << arud::scan(line.substr(0,pos), line.substr(pos+width)) << '\n';
        } catch (const std::range_error &) {
            std::cout << R"({"status":"invalid_utf8"})" << '\n';
        }
    }
}
#endif
