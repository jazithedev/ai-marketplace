<?php

declare(strict_types=1);

namespace App\Module\Shipping\Infrastructure\Carrier;

final readonly class ParcelWeight
{
    private const int GRAMS_PER_KILOGRAM = 1000;

    public function __construct(private int $grams)
    {
    }

    public function inKilograms(): int
    {
        return intdiv($this->grams, self::GRAMS_PER_KILOGRAM);
    }
}
