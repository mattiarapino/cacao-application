# Unser ML-Modell in einfachen Worten (für Video und Fragen)

**Frage des Modells:** Wie stark wird der Kakaopreis in den nächsten 20 Handelstagen (etwa ein Monat) schwanken?
Die Antwort ist eine Zahl wie „±11 %“: In etwa 2 von 3 Monaten bleibt der Preis innerhalb dieser Spanne.
Für den Einkauf heisst das: Bei 10'000 t sieht man direkt, in welcher Bandbreite die Kosten nächsten Monat liegen dürften (Hinweis auf der Procurement-Seite).

**Warum nicht „steigt oder fällt der Preis?“** Das haben wir zuerst getestet. Ergebnis: etwa 50 % Trefferquote, also Münzwurf, schlechter als die Regel „immer steigend“. Das ist bei Rohstoffpreisen bekannt: Die Richtung ist kaum vorhersagbar. Die *Stärke* der Schwankung dagegen schon, denn ruhige und unruhige Phasen halten oft eine Weile an. Darum beantwortet unser Modell die Risikofrage, passend zum Namen *Price Risk Tool*.

**Was das Modell liest (14 Merkmale pro Handelstag seit 2010):** bisherige Schwankung (20 und 60 Tage) und Preistrend, Regen gegenüber Normal in Côte d'Ivoire und Ghana (90 Tage), El-Niño-Index, Veränderung der Fondspositionen (CFTC), USD/CHF, Lieferketten-Index (GSCPI), Monat.

**Random Forest:** 200 Entscheidungsbäume lernen je einfache Regeln aus der Vergangenheit, z. B. „die letzten Wochen waren viel unruhiger als üblich → nächster Monat eher auch“. Jeder Baum gibt eine Prognose ab, der Durchschnitt aller Bäume ist das Ergebnis (Breiman, 2001; umgesetzt mit scikit-learn, Pedregosa et al., 2011).

**Kein Blick in die Zukunft:** Jede Quelle zählt erst ab ihrem Veröffentlichungstag (Wetter +7 Tage, Wechselkurse +7, CFTC +4, GSCPI einen Monat + 7 Tage, El Niño zwei Monate + 10 Tage). Der Regen-Normalwert stammt aus 1991–2009, also vor dem ersten Trainingstag. Ein Test prüft automatisch: Ändert man Preise nach einem Tag, bleiben die Merkmale dieses Tages gleich.

**Ehrlicher Test (Walk-forward):** Für jedes Jahr ab 2015 wird das Modell nur mit den Jahren davor trainiert (mit einem Monat Abstand) und dann auf diesem Jahr geprüft. So stammt jede Testzahl aus einer Zeit, die das Modell nie gesehen hat (2'972 Testtage). Feste Zufallszahl (Seed 42): jeder Lauf gibt dasselbe Ergebnis.

**Ergebnis (Stand Daten 24.11.2026; die App rechnet es nach jedem Update neu):**

| Methode | Durchschnittlicher Fehler (in % der echten Schwankung) |
|---|---|
| Random Forest (unser Modell) | 19.7 % |
| Regel „wie die letzten 60 Tage“ | 19.7 % |
| Regel „wie die letzten 20 Tage“ | 23.0 % |
| Lineares Modell | 23.3 % |

Unser Modell ist 14 % genauer als die naheliegende Regel „wie letzter Monat“ und gleichauf mit der besten einfachen Regel. Das sagen wir offen: Ein grosser Vorsprung wäre bei Finanzdaten eher ein Warnzeichen für einen Fehler.

**Was am meisten zählt:** fast nur die bisherige Schwankung (rund 98 % des Gewichts). Wetter und El Niño helfen für den *nächsten Monat* kaum; sie wirken über Saisons auf den Preis (siehe Supply-Seite). Auch das ist ein ehrliches Ergebnis.

**Grenzen:** Das Modell kennt nur Muster ab 2010. Plötzliche Ereignisse wie die Ernteausfälle 2024 können weit über die Prognose hinausgehen. Es sagt nicht, *wohin* der Preis geht, und ist keine Anlageberatung, sondern ein Signal neben dem Urteil des Einkaufsteams.

**Technik kurz:** `cocoa_risk/model_logic.py` (Merkmale, Test, Prognose), `views/model.py` (Seite), Training ca. 10 s, danach im Cache; nach jedem Daten-Update wird automatisch neu trainiert. Tests: `tests/test_model_logic.py`.
