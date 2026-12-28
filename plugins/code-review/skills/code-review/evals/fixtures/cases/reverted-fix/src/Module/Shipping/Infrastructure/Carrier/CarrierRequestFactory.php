<?php

declare(strict_types=1);

namespace App\Module\Shipping\Infrastructure\Carrier;

final readonly class CarrierRequestFactory
{
    /** @return array{address: string, weight_kg: int} */
    public function create(string $address, int $weightInGrams): array
    {
        return [
            'address' => $address,
            'weight_kg' => (new ParcelWeight($weightInGrams))->inKilograms(),
        ];
    }
}
