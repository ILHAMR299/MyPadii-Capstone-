<?php

namespace App\Services;

use RuntimeException;
use ZipArchive;

class StatisticsExportService
{
    private array $pages = [];
    private string $commands = '';
    private int $y = 800;

    public function excel(array $report): string
    {
        $filters = $report['filters'];
        $summary = $report['summary'];
        $summaryRows = [
            ['Laporan Statistik MyPadi'],
            ['Rentang', $this->periodName($filters['period'])],
            ['Tanggal mulai', $filters['from']],
            ['Tanggal akhir', $filters['to']],
            ['Dibuat', $report['generated_at']],
            [],
            ['Ringkasan', 'Nilai'],
            ['Total analisis', $summary['total']],
            ['Pengguna Telegram unik', $summary['unique_users']],
            ['Rata-rata per periode', $summary['average_per_period']],
            ['Hasil terbanyak', $summary['top_disease'] ?? 'Belum ada data'],
            ['Jumlah hasil terbanyak', $summary['top_disease_count']],
            [],
            ['Distribusi hasil', 'Jumlah', 'Persentase'],
        ];

        foreach ($report['disease_counts'] as $label => $count) {
            $share = $summary['total'] > 0 ? round(($count / $summary['total']) * 100, 1) : 0;
            $summaryRows[] = [$label, $count, $share];
        }

        $trendRows = [['Periode', 'Tanggal mulai', 'Tanggal akhir', 'Total analisis', 'Pengguna unik']];
        foreach ($report['buckets'] as $bucket) {
            $trendRows[] = [
                $bucket['label'], $bucket['start'], $bucket['end'], $bucket['total'], $bucket['unique_users'],
            ];
        }

        $detailRows = [['ID', 'Tanggal', 'Waktu WIB', 'Hasil klasifikasi', 'Pengguna Telegram', 'Confidence', 'Status']];
        foreach ($report['records'] as $record) {
            $detailRows[] = [
                $record['id'], $record['date'], $record['time'], $record['label'], $record['user'],
                $record['confidence'] === null ? '' : (float) $record['confidence'],
                $record['status'],
            ];
        }

        return $this->createWorkbook([
            'Ringkasan' => ['rows' => $summaryRows, 'widths' => [34, 24, 18], 'header_rows' => [7, 14], 'title_rows' => [1], 'filter_row' => 14],
            'Tren Periode' => ['rows' => $trendRows, 'widths' => [32, 18, 18, 20, 18], 'header_rows' => [1], 'filter_row' => 1],
            'Data Analisis' => ['rows' => $detailRows, 'widths' => [12, 16, 14, 32, 28, 16, 18], 'header_rows' => [1], 'filter_row' => 1],
        ]);
    }

    public function pdf(array $report): string
    {
        $this->pages = [];
        $this->commands = '';
        $this->y = 558;
        $this->startPage(false);

        $filters = $report['filters'];
        $summary = $report['summary'];
        $this->writeLine('LAPORAN STATISTIK MYPADI', 17, true);
        $this->writeLine('Periode: '.$this->periodName($filters['period']).' | '.$filters['from'].' sampai '.$filters['to'].' | Dibuat '.$report['generated_at'], 9);

        $this->drawTable('RINGKASAN', ['Metrik', 'Nilai'], [
            ['Total analisis', (string) $summary['total']],
            ['Pengguna Telegram unik', (string) $summary['unique_users']],
            ['Rata-rata per periode', (string) $summary['average_per_period']],
            ['Hasil terbanyak', ($summary['top_disease'] ?? 'Belum ada data').' ('.$summary['top_disease_count'].')'],
        ], [350, 420]);

        $trendRows = [];
        foreach ($report['buckets'] as $bucket) {
            $trendRows[] = [$bucket['label'], $bucket['start'], $bucket['end'], (string) $bucket['total'], (string) $bucket['unique_users']];
        }
        $this->drawTable('TREN PERIODE', ['Periode', 'Mulai', 'Sampai', 'Analisis', 'Pengguna'], $trendRows, [270, 125, 125, 120, 130]);

        $distributionRows = [];
        foreach ($report['disease_counts'] as $label => $count) {
            $share = $summary['total'] > 0 ? round(($count / $summary['total']) * 100, 1) : 0;
            $distributionRows[] = [$label, (string) $count, number_format($share, 1, ',', '.').'%'];
        }
        $this->drawTable('DISTRIBUSI HASIL', ['Kategori', 'Jumlah', 'Persentase'], $distributionRows, [440, 160, 170]);

        $this->finishPage();

        return $this->assemblePdf($this->pages);
    }

    private function createWorkbook(array $sheets): string
    {
        $temporaryFile = tempnam(sys_get_temp_dir(), 'mypadi-xlsx-');
        if ($temporaryFile === false) {
            throw new RuntimeException('Tidak dapat menyiapkan file laporan Excel.');
        }

        try {
            $zip = new ZipArchive();
            if ($zip->open($temporaryFile, ZipArchive::CREATE | ZipArchive::OVERWRITE) !== true) {
                throw new RuntimeException('Tidak dapat membuat file laporan Excel.');
            }

            $sheetNames = array_keys($sheets);
            $overrides = '';
            $sheetRelationships = '';
            foreach ($sheetNames as $index => $sheetName) {
                $sheetNumber = $index + 1;
                $overrides .= '<Override PartName="/xl/worksheets/sheet'.$sheetNumber.'.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>';
                $sheetRelationships .= '<Relationship Id="rId'.$sheetNumber.'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet'.$sheetNumber.'.xml"/>';
                $sheets[$sheetName]['name'] = $sheetName;
                $zip->addFromString('xl/worksheets/sheet'.$sheetNumber.'.xml', $this->worksheetXml($sheets[$sheetName]));
            }
            $styleRelationshipId = count($sheetNames) + 1;

            $workbookSheets = '';
            foreach ($sheetNames as $index => $sheetName) {
                $workbookSheets .= '<sheet name="'.$this->xml($sheetName).'" sheetId="'.($index + 1).'" r:id="rId'.($index + 1).'"/>';
            }

            $zip->addFromString('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                .'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                .'<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                .'<Default Extension="xml" ContentType="application/xml"/>'
                .'<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                .'<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                .$overrides.'</Types>');
            $zip->addFromString('_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                .'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                .'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                .'</Relationships>');
            $zip->addFromString('xl/workbook.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                .'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                .'<sheets>'.$workbookSheets.'</sheets></workbook>');
            $zip->addFromString('xl/_rels/workbook.xml.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                .'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                .$sheetRelationships.'<Relationship Id="rId'.$styleRelationshipId.'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                .'</Relationships>');
            $zip->addFromString('xl/styles.xml', $this->stylesXml());
            $zip->close();

            $contents = file_get_contents($temporaryFile);
            if ($contents === false) {
                throw new RuntimeException('File laporan Excel tidak dapat dibaca.');
            }
            return $contents;
        } finally {
            @unlink($temporaryFile);
        }
    }

    private function worksheetXml(array $rows): string
    {
        $settings = $rows;
        $rows = $settings['rows'];
        $sheetRows = '';
        foreach ($rows as $rowIndex => $row) {
            $rowNumber = $rowIndex + 1;
            $cells = '';
            foreach (array_values($row) as $columnIndex => $value) {
                $cellReference = $this->columnName($columnIndex + 1).$rowNumber;
                $style = in_array($rowNumber, $settings['title_rows'] ?? [], true)
                    ? 1
                    : (in_array($rowNumber, $settings['header_rows'] ?? [], true) ? 2 : 0);
                if ($settings['name'] === 'Ringkasan' && $rowNumber > 14 && $columnIndex === 2 && is_numeric($value)) {
                    $value = (float) $value / 100;
                    $style = 3;
                }
                if ($settings['name'] === 'Data Analisis' && $rowNumber > 1 && $columnIndex === 5 && is_numeric($value)) {
                    $style = 3;
                }
                if (is_int($value) || is_float($value)) {
                    $cells .= '<c r="'.$cellReference.'" s="'.$style.'" t="n"><v>'.$value.'</v></c>';
                } else {
                    $cells .= '<c r="'.$cellReference.'" s="'.$style.'" t="inlineStr"><is><t xml:space="preserve">'
                        .$this->xml((string) $value).'</t></is></c>';
                }
            }
            $sheetRows .= '<row r="'.$rowNumber.'">'.$cells.'</row>';
        }

        $columnDefinitions = '';
        foreach ($settings['widths'] as $index => $width) {
            $column = $index + 1;
            $columnDefinitions .= '<col min="'.$column.'" max="'.$column.'" width="'.$width.'" customWidth="1"/>';
        }
        $lastColumn = $this->columnName(count($settings['widths']));
        $lastRow = count($rows);
        $autoFilter = isset($settings['filter_row'])
            ? '<autoFilter ref="A'.$settings['filter_row'].':'.$lastColumn.$lastRow.'"/>'
            : '';
        $freezeRows = $settings['name'] === 'Ringkasan' ? 6 : 1;

        return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            .'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            .'<sheetViews><sheetView workbookViewId="0"><pane ySplit="'.$freezeRows.'" topLeftCell="A'.($freezeRows + 1).'" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            .'<cols>'.$columnDefinitions.'</cols><sheetData>'.$sheetRows.'</sheetData>'.$autoFilter.'</worksheet>';
    }

    private function stylesXml(): string
    {
        return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            .'<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            .'<numFmts count="1"><numFmt numFmtId="164" formatCode="0.0%"/></numFmts>'
            .'<fonts count="3"><font><sz val="11"/><name val="Aptos"/></font>'
            .'<font><b/><sz val="16"/><color rgb="FF244832"/><name val="Aptos Display"/></font>'
            .'<font><b/><color rgb="FFFFFFFF"/><name val="Aptos"/></font></fonts>'
            .'<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
            .'<fill><patternFill patternType="solid"><fgColor rgb="FF2D5A3B"/><bgColor indexed="64"/></patternFill></fill></fills>'
            .'<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>'
            .'<border><left style="thin"><color rgb="FFE1E7E1"/></left><right style="thin"><color rgb="FFE1E7E1"/></right>'
            .'<top style="thin"><color rgb="FFE1E7E1"/></top><bottom style="thin"><color rgb="FFE1E7E1"/></bottom><diagonal/></border></borders>'
            .'<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            .'<cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/>'
            .'<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
            .'<xf numFmtId="0" fontId="2" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>'
            .'<xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/></cellXfs>'
            .'<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>';
    }

    private function columnName(int $column): string
    {
        $name = '';
        while ($column > 0) {
            $remainder = ($column - 1) % 26;
            $name = chr(65 + $remainder).$name;
            $column = intdiv($column - 1, 26);
        }
        return $name;
    }

    private function xml(string $value): string
    {
        return htmlspecialchars($value, ENT_XML1 | ENT_QUOTES, 'UTF-8');
    }

    private function startPage(bool $continued): void
    {
        if ($this->commands !== '') {
            $this->finishPage();
        }
        $this->commands = '';
        $this->y = 558;
    }

    private function finishPage(): void
    {
        if ($this->commands !== '') {
            $this->pages[] = $this->commands;
            $this->commands = '';
        }
    }

    private function writeLine(string $text, int $size = 9, bool $bold = false): void
    {
        $encoded = iconv('UTF-8', 'Windows-1252//TRANSLIT//IGNORE', $text);
        $encoded = $encoded === false ? $text : $encoded;
        $lines = $encoded === '' ? [''] : explode("\n", wordwrap($encoded, 106, "\n", true));
        foreach ($lines as $line) {
            if ($this->y < 42) {
                $this->startPage(true);
            }
            $escaped = str_replace(['\\', '(', ')', "\r"], ['\\\\', '\\(', '\\)', ''], $line);
            $font = $bold ? 'F2' : 'F1';
            $this->commands .= 'BT /'.$font.' '.$size.' Tf 1 0 0 1 42 '.$this->y.' Tm ('.$escaped.") Tj ET\n";
            $this->y -= max(13, $size + 4);
        }
    }

    private function drawTable(string $title, array $headers, array $rows, array $widths): void
    {
        if ($this->y < 130) {
            $this->startPage(true);
        }
        $this->writeLine('', 2);
        $this->writeLine($title, 12, true);
        $this->drawTableRow($headers, $widths, true);
        foreach ($rows as $row) {
            $wrapped = [];
            $maxLines = 1;
            foreach ($row as $index => $value) {
                $encoded = iconv('UTF-8', 'Windows-1252//TRANSLIT//IGNORE', (string) $value);
                $encoded = $encoded === false ? (string) $value : $encoded;
                $maxCharacters = max(8, (int) floor(($widths[$index] - 10) / 4.6));
                $wrapped[$index] = explode("\n", wordwrap($encoded, $maxCharacters, "\n", true));
                $maxLines = max($maxLines, count($wrapped[$index]));
            }
            $rowHeight = max(22, $maxLines * 10 + 8);
            if ($this->y - $rowHeight < 42) {
                $this->startPage(true);
                $this->drawTableRow($headers, $widths, true);
            }
            $this->drawTableRow($wrapped, $widths, false);
        }
        $this->y -= 9;
    }

    private function drawTableRow(array $cells, array $widths, bool $header): void
    {
        $wrapped = [];
        $maxLines = 1;
        foreach ($cells as $index => $cell) {
            if (is_array($cell)) {
                $wrapped[$index] = $cell;
            } else {
                $encoded = iconv('UTF-8', 'Windows-1252//TRANSLIT//IGNORE', (string) $cell);
                $encoded = $encoded === false ? (string) $cell : $encoded;
                $wrapped[$index] = explode("\n", wordwrap($encoded, max(8, (int) floor(($widths[$index] - 10) / 4.6)), "\n", true));
            }
            $maxLines = max($maxLines, count($wrapped[$index]));
        }
        $height = max(22, $maxLines * 10 + 8);
        $x = 36;
        $bottom = $this->y - $height;
        if ($header) {
            $this->commands .= '0.176 0.353 0.231 rg 36 '.$bottom.' 770 '.$height." re f\n";
        }
        foreach ($widths as $index => $width) {
            $this->commands .= ($header ? '1 1 1 RG ' : '0.82 0.86 0.82 RG ').'0.5 w '.$x.' '.$bottom.' '.$width.' '.$height." re S\n";
            foreach ($wrapped[$index] as $lineIndex => $line) {
                $escaped = str_replace(['\\', '(', ')', "\r"], ['\\\\', '\\(', '\\)', ''], $line);
                $color = $header ? '1 1 1 rg ' : '0.13 0.17 0.14 rg ';
                $font = $header ? 'F2' : 'F1';
                $textY = $this->y - 14 - ($lineIndex * 10);
                $this->commands .= $color.'BT /'.$font.' 8 Tf 1 0 0 1 '.($x + 5).' '.$textY.' Tm ('.$escaped.") Tj ET\n";
            }
            $x += $width;
        }
        $this->y = $bottom;
    }

    private function assemblePdf(array $pages): string
    {
        $objects = [];
        $objects[1] = '<< /Type /Catalog /Pages 2 0 R >>';
        $pageIds = [];
        foreach ($pages as $index => $commands) {
            $pageId = 5 + ($index * 2);
            $contentId = $pageId + 1;
            $pageIds[] = $pageId.' 0 R';
            $compressed = gzcompress($commands);
            $objects[$pageId] = '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] '
                .'/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents '.$contentId.' 0 R >>';
            $objects[$contentId] = '<< /Length '.strlen($compressed).' /Filter /FlateDecode >>' . "\nstream\n"
                .$compressed."\nendstream";
        }
        $objects[2] = '<< /Type /Pages /Count '.count($pages).' /Kids ['.implode(' ', $pageIds).'] >>';
        $objects[3] = '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>';
        $objects[4] = '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>';
        ksort($objects);

        $pdf = "%PDF-1.4\n%\xE2\xE3\xCF\xD3\n";
        $offsets = [0];
        foreach ($objects as $id => $object) {
            $offsets[$id] = strlen($pdf);
            $pdf .= $id." 0 obj\n".$object."\nendobj\n";
        }
        $xrefOffset = strlen($pdf);
        $maxId = max(array_keys($objects));
        $pdf .= "xref\n0 ".($maxId + 1)."\n0000000000 65535 f \n";
        for ($id = 1; $id <= $maxId; $id++) {
            $pdf .= sprintf('%010d 00000 n ', $offsets[$id] ?? 0)."\n";
        }
        $pdf .= "trailer\n<< /Size ".($maxId + 1)." /Root 1 0 R >>\nstartxref\n".$xrefOffset."\n%%EOF";
        return $pdf;
    }

    private function periodName(string $period): string
    {
        return match ($period) {
            'daily' => 'Harian',
            'weekly' => 'Mingguan',
            default => 'Bulanan',
        };
    }
}
