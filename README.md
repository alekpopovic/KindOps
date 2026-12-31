# KindOps

Paket je u [KindOps/](KindOps/README.md) da runner radi u Git root-u, a provere i evidencija ne ulaze u sliku aplikacije. Vidi [ugovor](KindOps/MONOREPO.md) i [lokalni pristup](KindOps/DASHBOARDS.md). Koristi samo pouzdane autore na main. Zaštita grane je opciona. Testovi paketa se pokreću sa `(cd KindOps && python3 -m unittest discover -s tests)`.

## Komande iz Git root-a

- `make doctor` proverava Linux, alate, Docker, DNS, portove i resurse bez izmene sistema. Očekuj OK, opcioni alati su INFO. Ako nedostaje DNS, upiši `127.0.0.1 harbor.test` u /etc/hosts pomoću `sudoedit /etc/hosts` i ponovi. Pragovi 4 GiB dostupne memorije i 15 GiB prostora su početna procena. Za zauzet port proveri vlasnika pomoću `ss -ltnp`. Zaustavi samo svoj proces.
- `make init` kreira privatne fajlove jednom. Posle OK popuni KindOps/.local/config.json po uputstvu paketa. Dozvole direktorijuma su 0700, fajlova 0600. Ne upisuj tajne u Git.
