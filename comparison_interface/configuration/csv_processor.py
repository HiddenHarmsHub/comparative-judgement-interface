from csv import DictReader


class CsvProcessor:
    """A special validation class to validate a csv file used to descibe the group/item config."""

    def _get_multilingual_field(self, row, key, languages):
        main_language_string = row.get(key, None)
        if len(languages) == 1 or main_language_string is None:
            return main_language_string
        first_language = languages[0]
        translations = {first_language: main_language_string}
        for column in row:
            if column != key and column.startswith(key):
                language = column.replace(key, '').strip().lower()
                if language in languages:
                    translations[language] = row.get(key, None)
        return translations


    def create_config_from_csv(self, file, languages):
        """Expand and restructure the data."""
        with open(file, mode='r') as csv_input:
            by_group = {}
            image_data = DictReader(csv_input)
            image_data.fieldnames = [x.lower() for x in image_data.fieldnames]
            for entry in image_data:
                if "item name" not in entry:
                    entry["item name"] = entry["item display name"].lower().replace(" ", "_")
                if "group display name" not in entry:
                    entry["group display name"] = "default"
                if "group name" not in entry:
                    entry["group name"] = entry["group display name"].lower().replace(" ", "_")
                if entry["group name"] not in by_group:
                    by_group[entry["group name"]] = {
                        "name": entry["group name"],
                        "displayName": entry["group display name"],
                        "items": [],
                    }
                item = {
                    "name": entry["item name"],
                    "displayName": self._get_multilingual_field(entry, "item display name", languages),
                    "imageName": entry["image"],
                    "imageDescription": self._get_multilingual_field(entry, "item description", languages),
                }
                if item["imageDescription"] in ['None', 'none']:
                    item["imageDescription"] = None
                by_group[entry["group name"]]["items"].append(item)
            groups = []
            for entry in by_group:
                groups.append(by_group[entry])
        return {"groups": groups, "weightConfiguration": "equal"}
