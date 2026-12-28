<?php

declare(strict_types=1);

namespace App\Module\Shipping\Domain\Event;

final readonly class TrackingCode
{
    public function __construct(public string $value)
    {
    }
}
