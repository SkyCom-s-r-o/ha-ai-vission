# AI Vision by SkyCom – slovenský návod

**Vidieť viac než len pohyb.** Univerzálna integrácia pre Home Assistant; funguje nad existujúcou entitou kamery, nie iba s Reolinkom. Bez vlastného servera, MQTT, registrácie či predplatného SkyCom. Potrebuješ vlastný OpenAI API kľúč a API fakturáciu.

## Inštalácia

1. V HACS alebo kompatibilnom správcovi vlastných integrácií pridaj repozitár https://github.com/SkyCom-s-r-o/ha-ai-vission ako Integration. Ak vyžaduje vydanie a nie je dostupná vetva main, použij manuálnu inštaláciu.
2. Alternatívne stiahni ZIP zo záložky Actions (úspešný build) alebo zdrojový ZIP z GitHubu. Priečinok custom_components/skycom_ai_vision skopíruj do /config/custom_components/skycom_ai_vision. Zálohuj konfiguráciu a reštartuj HA.
3. Nastavenia → Zariadenia a služby → Pridať integráciu → AI Vision by SkyCom.
4. Zadaj názov, kameru, API kľúč z https://platform.openai.com/api-keys, model gpt-5.4-mini. Na prvý test zvoľ manual, jednu snímku, mesačný limit 5 USD a nastav masky súkromia. Potvrď odosielanie do OpenAI iba pri oprávnenom použití.
5. V zariadení stlač Analyzovať teraz. Skontroluj stav, popis, senzory a náklady. Prvé volanie je platené.
6. V Konfigurovať zvoľ event alebo hybrid a vyber detekčné entity. Pre každú ďalšiu kameru pridaj ďalšiu inštanciu.

## Príklad Reolink Tiguan

Názov zariadenia: Tiguan AI Vision. Vyber skutočnú kamerovú entitu s kvalitným snapshotom, potom binary_sensor pre detekciu vozidla, osoby a zvieraťa, ak existujú. Názvy entít sa líšia. Udalosti spúšťa prechod off → on. Ak je práve analýza alebo cooldown, ďalšia udalosť sa neukladá do fronty. Bez detekčných senzorov použi manual alebo interval.

Po analýze sa aktualizujú binárne senzory (vozidlo, osoba, smetiari, sanitka, polícia, motorka, zviera atď.), číselné počty, popis, čas analýzy, náklady a ďalšie metriky. Pri novej pozitívnej kategórii vznikne HA udalosť. Po vypršaní platnosti (štandardne 90 s) sa výsledky zmenia na unknown, nie off. Výsledok nie je sledovanie konkrétneho objektu; aj zaparkované autá môžu byť započítané.

## Vlastné kategórie a masky

V nastaveniach je JSON pole kategórií. Napríklad:

    [{"id":"odvoz","name":"Odvoz odpadu","type":"event","prompt":"Je viditeľné zdvíhanie alebo vyprázdňovanie kontajnera smetiarskym vozidlom?"}]

Typy binary, count, text, event. AI musí vrátiť null pri neistote. Vlastné kategórie sa vytvoria po reload. Masky sú obdĺžniky v relatívnych súradniciach:

    [[0,0,1,0.25]]

Toto zakryje horných 25 % obrazu. Orez napr. [0.1,0.25,0.9,1] sa aplikuje po maskovaní. Nejde o automatické rozmazanie tvárí/EČV. Neodosielaj obraz neoprávnených kamier.

## Rozpočet a súkromie

Predvolene 200 API pokusov denne, 10 USD mesačne na kameru, 3 snímky, 15 s cooldown. Počítadlá sú trvalé a používajú UTC. Náklady sú lokálny konzervatívny odhad; nie garantovaný limit faktúry. Pri nejasnom výsledku fakturácie zostane rezervácia v rozpočte. Model sa dá meniť, pre vlastný model nastav jeho ceny. Ostatné modely musia podporovať obrázky a striktne štruktúrovaný Responses výstup.

API kľúč je uložený v HA konfigurácii, nie v repozitári. Obrázky sa neposielajú do SkyComu. Voliteľná posledná maskovaná snímka je len v RAM. Lokálna história obsahuje posledných 100 metadát, HA Recorder môže uchovávať ďalšiu históriu nezávisle. Vypnutím histórie sa odstráni vlastný záznam integrácie, nie Recorder. OpenAI store=false nie je záruka nulovej retencie.

## Diagnostika

Ak je status error, skontroluj last_error, funkčnosť camera entity, API billing a prístup k modelu. Pri monthly_limit alebo daily_limit integrácia ďalší platený request nespustí. Pri rate_limit počká na ďalšiu udalosť po 120 s. Nesprávny kľúč oprav v Configure. Ak HA nemá snapshot, vyber inú kamerovú entitu. Reálnu presnosť vždy over na vlastných záberoch.

Podrobnejšie: [konfigurácia](configuration.md), [náklady a súkromie](privacy.md), [dashboard](../examples/dashboard.yaml), [automatizácia](../examples/automations.yaml).
