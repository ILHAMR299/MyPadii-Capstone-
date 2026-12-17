<?php

namespace App\Services;

use Carbon\Carbon;
use Carbon\CarbonInterface;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\ValidationException;

class StatisticsReportBuilder
{
    private const TIMEZONE = 'Asia/Jakarta';

    private const MONTHS = [
        1 => 'Jan', 2 => 'Feb', 3 => 'Mar', 4 => 'Apr', 5 => 'Mei', 6 => 'Jun',
        7 => 'Jul', 8 => 'Agu', 9 => 'Sep', 10 => 'Okt', 11 => 'Nov', 12 => 'Des',
    ];

    public function defaultFilters(string $period = 'monthly'): array
    {
        $period = in_array($period, ['daily', 'weekly', 'monthly'], true) ? $period : 'monthly';
        $today = Carbon::now(self::TIMEZONE)->startOfDay();
        $from = match ($period) {
            'daily' => $today->copy()->subDays(29),
            'weekly' => $today->copy()->startOfWeek(Carbon::MONDAY)->subWeeks(11),
            default => $today->copy()->startOfMonth()->subMonths(11),
        };

        return [
            'period' => $period,
            'from' => $from->toDateString(),
            'to' => $today->toDateString(),
        ];
    }

    public function build(array $input, bool $includeRecords = false): array
    {
        $filters = $this->normalizeFilters($input);
        $from = Carbon::createFromFormat('!Y-m-d', $filters['from'], self::TIMEZONE);
        $to = Carbon::createFromFormat('!Y-m-d', $filters['to'], self::TIMEZONE);

        $buckets = $this->makeBuckets($filters['period'], $from, $to);
        $bucketKeys = array_fill_keys(array_keys($buckets), true);
        $startUtc = $from->copy()->startOfDay()->utc()->format('Y-m-d H:i:s');
        $endUtc = $to->copy()->addDay()->startOfDay()->utc()->format('Y-m-d H:i:s');

        $rows = DB::table('telegram_analyses')
            ->select([
                'id', 'created_at', 'disease_label', 'confidence_score', 'status',
                'telegram_user_id', 'telegram_username', 'telegram_first_name',
            ])
            ->where('created_at', '>=', $startUtc)
            ->where('created_at', '<', $endUtc)
            ->orderBy('created_at')
            ->get();

        $diseaseCounts = [];
        $uniqueUsers = [];
        $records = [];

        foreach ($rows as $row) {
            $createdAt = Carbon::parse($row->created_at, 'UTC')->setTimezone(self::TIMEZONE);
            $bucketKey = $this->bucketKey($filters['period'], $createdAt);
            if (! isset($bucketKeys[$bucketKey])) {
                continue;
            }

            $label = (string) $row->disease_label;
            $buckets[$bucketKey]['total']++;
            $buckets[$bucketKey]['diseases'][$label] = ($buckets[$bucketKey]['diseases'][$label] ?? 0) + 1;
            $diseaseCounts[$label] = ($diseaseCounts[$label] ?? 0) + 1;

            if ($row->telegram_user_id !== null) {
                $userId = (string) $row->telegram_user_id;
                $uniqueUsers[$userId] = true;
                $buckets[$bucketKey]['unique_users'][$userId] = true;
            }

            if ($includeRecords) {
                $records[] = [
                    'id' => (int) $row->id,
                    'date' => $createdAt->format('d/m/Y'),
                    'time' => $createdAt->format('H:i'),
                    'label' => $label,
                    'user' => $row->telegram_username
                        ? '@'.$row->telegram_username
                        : ($row->telegram_first_name ?: 'Pengguna Telegram'),
                    'confidence' => $row->confidence_score === null ? null : (float) $row->confidence_score,
                    'status' => $row->status ?: 'completed',
                ];
            }
        }

        foreach ($buckets as &$bucket) {
            $bucket['unique_users'] = count($bucket['unique_users']);
            ksort($bucket['diseases']);
        }
        unset($bucket);
        ksort($diseaseCounts);
        arsort($diseaseCounts);

        $total = $rows->count();
        $topDisease = array_key_first($diseaseCounts);

        return [
            'filters' => $filters,
            'summary' => [
                'total' => $total,
                'unique_users' => count($uniqueUsers),
                'average_per_period' => count($buckets) > 0 ? round($total / count($buckets), 1) : 0,
                'top_disease' => $topDisease,
                'top_disease_count' => $topDisease === null ? 0 : $diseaseCounts[$topDisease],
                'category_count' => count($diseaseCounts),
            ],
            'buckets' => array_values($buckets),
            'disease_counts' => $diseaseCounts,
            'records' => $records,
            'generated_at' => Carbon::now(self::TIMEZONE)->format('d/m/Y H:i').' WIB',
        ];
    }

    private function normalizeFilters(array $input): array
    {
        $period = $input['period'] ?? 'monthly';
        if (! in_array($period, ['daily', 'weekly', 'monthly'], true)) {
            throw ValidationException::withMessages(['period' => 'Pilih rentang harian, mingguan, atau bulanan.']);
        }

        $defaults = $this->defaultFilters($period);
        $from = $input['from'] ?? $defaults['from'];
        $to = $input['to'] ?? $defaults['to'];

        if (! is_string($from) || ! is_string($to)
            || ! preg_match('/^\d{4}-\d{2}-\d{2}$/', $from)
            || ! preg_match('/^\d{4}-\d{2}-\d{2}$/', $to)
            || ! checkdate((int) substr($from, 5, 2), (int) substr($from, 8, 2), (int) substr($from, 0, 4))
            || ! checkdate((int) substr($to, 5, 2), (int) substr($to, 8, 2), (int) substr($to, 0, 4))) {
            throw ValidationException::withMessages(['from' => 'Tanggal laporan tidak valid.']);
        }

        if ($from > $to) {
            throw ValidationException::withMessages(['from' => 'Tanggal mulai harus sebelum tanggal akhir.']);
        }

        return compact('period', 'from', 'to');
    }

    private function makeBuckets(string $period, CarbonInterface $from, CarbonInterface $to): array
    {
        $cursor = match ($period) {
            'daily' => $from->copy()->startOfDay(),
            'weekly' => $from->copy()->startOfWeek(Carbon::MONDAY),
            default => $from->copy()->startOfMonth(),
        };
        $end = match ($period) {
            'daily' => $to->copy()->startOfDay(),
            'weekly' => $to->copy()->startOfWeek(Carbon::MONDAY),
            default => $to->copy()->startOfMonth(),
        };

        $buckets = [];
        while ($cursor->lessThanOrEqualTo($end)) {
            $start = $cursor->copy();
            $bucketEnd = match ($period) {
                'daily' => $start->copy(),
                'weekly' => $start->copy()->addDays(6),
                default => $start->copy()->endOfMonth(),
            };
            $visibleStart = $start->lessThan($from) ? $from->copy()->startOfDay() : $start;
            $visibleEnd = $bucketEnd->greaterThan($to) ? $to->copy()->startOfDay() : $bucketEnd;
            $key = $this->bucketKey($period, $start);
            $buckets[$key] = [
                'key' => $key,
                'start' => $visibleStart->format('Y-m-d'),
                'end' => $visibleEnd->format('Y-m-d'),
                'label' => $this->bucketLabel($period, $visibleStart, $visibleEnd),
                'short_label' => $this->bucketShortLabel($period, $start),
                'total' => 0,
                'unique_users' => [],
                'diseases' => [],
            ];

            match ($period) {
                'daily' => $cursor->addDay(),
                'weekly' => $cursor->addWeek(),
                default => $cursor->addMonth(),
            };
        }

        return $buckets;
    }

    private function bucketKey(string $period, CarbonInterface $date): string
    {
        return match ($period) {
            'daily' => $date->format('Y-m-d'),
            'weekly' => $date->copy()->startOfWeek(Carbon::MONDAY)->format('Y-m-d'),
            default => $date->format('Y-m-01'),
        };
    }

    private function bucketLabel(string $period, CarbonInterface $start, CarbonInterface $end): string
    {
        if ($period === 'daily') {
            return $this->formatDate($start, true);
        }
        if ($period === 'monthly') {
            return self::MONTHS[(int) $start->format('n')].' '.$start->format('Y');
        }

        return 'Pekan '.$start->format('d').'–'.$end->format('d').' '
            .self::MONTHS[(int) $start->format('n')].' '.$start->format('Y');
    }

    private function bucketShortLabel(string $period, CarbonInterface $start): string
    {
        return match ($period) {
            'daily' => $start->format('d').' '.self::MONTHS[(int) $start->format('n')],
            'weekly' => 'P'.$start->format('d/m'),
            default => self::MONTHS[(int) $start->format('n')].' '.$start->format('y'),
        };
    }

    private function formatDate(CarbonInterface $date, bool $withYear = false): string
    {
        return $date->format('d').' '.self::MONTHS[(int) $date->format('n')]
            .($withYear ? ' '.$date->format('Y') : '');
    }
}
